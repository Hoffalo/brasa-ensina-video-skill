"""Step 1 (rough cut): snap planned keep-ranges to the voice energy of each take.

Usage: python snap_takes.py plan.json transcript.json wav_dir cuts.json

plan.json:
  {"clips": {"IMG_2914": 34.467, ...},          # each take's start on the raw sequence (s)
   "keep": [["label", "IMG_2914", 0.52, 34.0],  # take, raw-sequence in/out at word boundaries
            ["label", "IMG_2916", "all"]]}       # "all" = first to last transcript word of the take
transcript.json: Premiere transcript export (segments -> words, times on the raw sequence).
wav_dir: <take>.wav, 16 kHz mono.

The transcript's word times drift, so they only locate the region: IN moves to the voiced onset, OUT to ~0.08 s
after the last voiced frame, and neither crosses into a neighbouring word that the plan drops.
Generalised from snap_res.py (videoaula resiliencia) for the Pitch BRASA videoaula.
"""
import json, sys, wave
import numpy as np

HOP = 0.01
TAIL = 0.08          # Lorenzo trims tails to ~0.08 s (rough-cut.md)
LEAD = 0.04
VOICE_ABOVE_FLOOR_DB = 9.0


def envelope(path):
    w = wave.open(path)
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768.0
    n = int(w.getframerate() * HOP)
    m = len(x) // n
    db = 20 * np.log10(np.sqrt((x[:m * n].reshape(m, n) ** 2).mean(1) + 1e-12))
    return db, np.percentile(db, 15) + VOICE_ABOVE_FLOOR_DB


def take_words(words, start, end):
    return [w for w in words if start <= w["start"] + w["duration"] / 2 < end]


def snap(db, thr, nominal_in, nominal_out, lo, hi):
    dur = len(db) * HOP
    k = int(nominal_in / HOP)
    if db[k] < thr:                                       # inside silence: walk forward to the onset
        j = k
        while j < k + 30 and db[j] < thr:
            j += 1
        k = j
    while k > 0 and (k - 1) * HOP > lo and db[k - 1] >= thr - 3:
        k -= 1
    src_in = max(lo, k * HOP - LEAD)
    k = min(int(nominal_out / HOP), len(db) - 1)
    while (k + 1) * HOP < hi and k + 8 < len(db) and (db[k + 1] >= thr - 3 or db[k + 2:k + 8].max() >= thr):
        k += 1
    src_out = min(hi, k * HOP + TAIL, dur - 0.02)
    return src_in, src_out


def main(plan_path, transcript_path, wav_dir, out_path):
    plan = json.load(open(plan_path, encoding="utf-8"))
    words = [w for s in json.load(open(transcript_path, encoding="utf-8"))["segments"] for w in s["words"]]
    starts = plan["clips"]
    ends = {}
    ordered = sorted(starts.items(), key=lambda kv: kv[1])
    for (name, s), nxt in zip(ordered, ordered[1:] + [(None, 1e9)]):
        ends[name] = nxt[1]
    cache, out = {}, []
    for item in plan["keep"]:
        label, take = item[0], item[1]
        c = starts[take]
        tw = take_words(words, c, ends[take])
        if item[2] == "all":
            t_in, t_out = tw[0]["start"], tw[-1]["start"] + tw[-1]["duration"]
        else:
            t_in, t_out = item[2], item[3]
        before = [w["start"] + w["duration"] for w in tw if w["start"] + w["duration"] <= t_in + 0.01]
        after = [w["start"] for w in tw if w["start"] >= t_out - 0.01]
        lo = (max(before) - c + 0.03) if before else 0.0
        hi = (min(after) - c - 0.03) if after else 1e9
        if take not in cache:
            cache[take] = envelope(f"{wav_dir}/{take}.wav")
        db, thr = cache[take]
        src_in, src_out = snap(db, thr, t_in - c, t_out - c, lo, hi)
        out.append({"label": label, "file": take, "in": round(src_in, 3), "out": round(src_out, 3)})
        print(f"{label:40s} {take:10s} in {src_in:7.2f} (nom {t_in - c:7.2f})  "
              f"out {src_out:7.2f} (nom {t_out - c:7.2f})  len {src_out - src_in:5.1f}")
    json.dump(out, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("total", round(sum(o["out"] - o["in"] for o in out), 1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
