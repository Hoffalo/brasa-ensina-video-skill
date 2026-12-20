"""Cut breaths and dead air out of a rough cut, the way Lorenzo does it by hand.

usage: python breaths.py cuts.json media_dir out.json
  cuts.json: [{"file": "IMG_1327", "in": s, "out": s, "label": ...}]  (source seconds, .MOV in media_dir)
  out.json : the same clips, split around every breath/pause that should go, plus "removed" for the notes.

Rule (learned from Lorenzo's edit of "videoaula organizacao", 2026-12-20):
  Speech = 30 ms-smoothed RMS above (speech median - SPEECH_DROP_DB). Anything between two speech runs is a gap.
  A gap goes when it lasts >= ALWAYS_CUT_S, or lasts >= MIN_GAP_S and holds >= MIN_BREATH_S of breath
  (frames > noise floor + 3 dB that are noise-like: spectral flatness > 0.2). On the waveform a breath is
  a low, flat bar, sometimes rising slightly, ~15-25 dB under the voice.
  The cut keeps TAIL_S after the last speech frame and LEAD_S before the next one. Clip edges get the same pads.
Tuned against that edit (frame level, on the frames of CORTE v1): precision 0.70, recall 0.71, total length
425.9 s vs Lorenzo's 426.9 s. It is a first pass: Lorenzo still reviews, and it does not remove words
(lead-ins like "Bom," / "E" in the middle of a block are a separate rule in rough-cut.md).
"""
import json, os, subprocess, sys, wave
import numpy as np

SPEECH_DROP_DB = 16.0
MIN_GAP_S, ALWAYS_CUT_S, MIN_BREATH_S = 0.25, 0.45, 0.10
TAIL_S, LEAD_S = 0.08, 0.05
SR, HOP, WIN = 16000, 160, 400
VIDEO_EXT = {".mov", ".mp4", ".mxf", ".wav"}


def load_audio(media_dir, name, cache):
    wav = os.path.join(cache, name + ".wav")
    if not os.path.exists(wav):
        src = next(os.path.join(media_dir, f) for f in os.listdir(media_dir) 
                   if os.path.splitext(f)[0] == name and os.path.splitext(f)[1].lower() in VIDEO_EXT)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vn", "-ac", "1", "-ar", str(SR), wav], check=True)
    w = wave.open(wav)
    return np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768.0


def envelope(x):
    n = (len(x) - WIN) // HOP
    frames = x[np.arange(WIN)[None, :] + HOP * np.arange(n)[:, None]] * np.hanning(WIN)
    rms = 20 * np.log10(np.sqrt((frames ** 2).mean(1)) + 1e-9)
    spec = np.abs(np.fft.rfft(frames, n=512)) + 1e-9
    flatness = np.exp(np.log(spec).mean(1)) / spec.mean(1)
    return np.convolve(rms, np.ones(3) / 3, "same"), flatness


def speech_runs(rms, start, end, speech_level):
    """Index ranges [a, b) of speech frames inside [start, end)."""
    is_speech = rms[start:end] > speech_level - SPEECH_DROP_DB
    edges = np.flatnonzero(np.diff(np.r_[0, is_speech.astype(int), 0]))
    return [(start + a, start + b) for a, b in zip(edges[::2], edges[1::2])]


def gap_goes(rms, flatness, a, b, floor):
    seconds = (b - a) * HOP / SR
    breath = ((rms[a:b] > floor + 3) & (flatness[a:b] > 0.2)).sum() * HOP / SR
    return seconds >= ALWAYS_CUT_S or (seconds >= MIN_GAP_S and breath >= MIN_BREATH_S)


def split_clip(clip, rms, flatness, speech_level, floor):
    fps = SR / HOP
    runs = speech_runs(rms, int(clip["in"] * fps), int(clip["out"] * fps), speech_level)
    if not runs:
        return [clip], []
    pieces, removed = [], []
    piece_start = max(clip["in"], runs[0][0] / fps - LEAD_S)
    for (a0, a1), (b0, b1) in zip(runs, runs[1:]):
        if gap_goes(rms, flatness, a1, b0, floor):
            cut_from, cut_to = a1 / fps + TAIL_S, b0 / fps - LEAD_S
            pieces.append(dict(clip, **{"in": round(piece_start, 3), "out": round(cut_from, 3)}))
            removed.append({"file": clip["file"], "from": round(cut_from, 3), "to": round(cut_to, 3)})
            piece_start = cut_to
    pieces.append(dict(clip, **{"in": round(piece_start, 3), "out": round(min(clip["out"], runs[-1][1] / fps + TAIL_S), 3)}))
    return pieces, removed


def main(cuts_path, media_dir, out_path):
    cache = os.path.join(os.path.dirname(os.path.abspath(out_path)), "_wav")
    os.makedirs(cache, exist_ok=True)
    clips, removed, env = json.load(open(cuts_path, encoding="utf-8")), [], {}
    result = []
    for clip in clips:
        if clip["file"] not in env:
            rms, flat = envelope(load_audio(media_dir, clip["file"], cache))
            env[clip["file"]] = (rms, flat, np.median(rms[rms > np.percentile(rms, 60)]), np.percentile(rms, 5))
        rms, flat, speech_level, floor = env[clip["file"]]
        pieces, gone = split_clip(clip, rms, flat, speech_level, floor)
        result += pieces
        removed += gone
    json.dump({"clips": result, "removed": removed}, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(clips)} clips -> {len(result)}; {len(removed)} breaths/pauses cut, "
          f"{sum(r['to'] - r['from'] for r in removed):.1f} s removed")


if __name__ == "__main__":
    main(*sys.argv[1:4])
