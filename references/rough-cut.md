# Step 1: rough cut

Goal: one clean jump-cut stringout on V1/A1 that follows the script, using only real takes.

## Process
1. **Script → lines.** PDF → text (pypdf) → numbered narration lines (one per sentence/clause, grouped by BLOCO)
   saved as `<ep>_lines.json`.
2. **Transcribe EVERY raw file** with `scripts/transcribe.py <video> <out.json>`. It runs faster-whisper large-v3
   on the GPU with word_timestamps, vad_filter=True and condition_on_previous_text=False; without that last setting,
   retake loops hallucinate repeated lines. Audio is fed as a 16 kHz numpy array because the bundled PyAV is broken.
   A user-supplied transcript usually covers only one file, so always transcribe all footage. It can also be a
   transcript of the user's whole raw SEQUENCE (times on the timeline, not in the source, even if it is named after
   one clip): subtract each clip's timeline start.
3. **Identify the episode's files by content.** Several episodes may be recorded the same day. The host may have
   recorded the blocks OUT OF ORDER (one file per block, e.g. the trilhas de GG videoaulas): map each file to its
   script block and put the cut back in script order.
4. **Align** transcript segments to script lines (`align.py`, difflib over normalised words). The result is a list of
   candidate takes per line.
5. **Choose the take per line:**
   - **Loudness first.** Run ffmpeg `volumedetect` on every candidate. Real projected takes are ≈ −18.5 dB mean with
     peaks ≈ 0 dB; practice / half-voice takes are −21…−25 dB mean with peaks −4…−8. Discard anything more than
     ~2 dB quieter than the loudest takes of that line.
   - Then voice confidence, looking at the camera, and the full sentence delivered.
   - **Prefer the LAST complete loud take.** Always look a few seconds around a candidate; a later, better, complete
     version usually exists. A take that starts well and fails halfway is not a take.
   - Check whether the host is on camera with face crop sheets (`gaze.py`). Practice looks like leaning toward the
     computer, head low in frame, eyes down. Also reject takes with long internal pauses (ffmpeg silencedetect),
     odd delivery, or distracting gestures.
5b. **Identical files.** The raw sequence can hold the same file twice under two names (IMG_2914(1).mov and
   IMG_2914.mov on Pitch BRASA). Two "takes" with identical length and loudness are a duplicate: check with `cmp`
   before treating them as a retake; the ASR can transcribe the same audio slightly differently.
6. **Cut points.** Whisper word timings drift 0.3–1 s; use them only to find the region, then snap to the energy
   envelope (`edges.py`).
   - IN at voice onset (0–0.05 s before).
   - OUT ~0.08 s after the last voiced sound (0.15 s at most). Never clip the end of a word. (Lorenzo trimmed my
     0.18 s tails back to ~0.08 s on the organizacao videoaula.)
   - **Keep sentences whole (user rule):** each clip carries a complete sentence. Never cut it short because the
     next clip covers the rest, and never build a sentence from 3–6 fragments; that hurts clarity and fluidity
     (the user had to extend many clips on Onde aplicar). Prefer one complete take with a small stumble over a
     stitched one.
   - Split a line only to remove a long pause (> ~0.8 s) or a restart, never mid-phrase.
   - Drop throat-clearing lead-ins ("Bom,", "Agora,", "Ok,", a lone "É") when the line works without them, also in
     the MIDDLE of a block, not only at the start of a take.
   - Keep extra natural lines that strengthen the script.
   With a Premiere transcript of the raw sequence, write `plan.json` (take start on the sequence + keep ranges, or
   `"all"` for a whole take) and run `python scripts/snap_takes.py plan.json transcript.json wav_dir cuts.json`
   (generic version of snap_res.py; used on Pitch BRASA).
6b. **Cut every breath (user rule, 2026-12-20).** After the takes are chosen, remove the breaths and dead air
   between phrases inside each clip, so the cut has a jump at every breath. Run
   `python scripts/breaths.py cuts.json <media_dir> cuts_breaths.json` and build the sequence from its `clips`.
   How a breath looks, in numbers an AI can measure (from the 60 breaths Lorenzo cut by hand):
   - On the waveform: a low, nearly flat bar between two words, sometimes rising slightly into the next word.
   - Level: peak ~17 dB (8–30) under the speech median, body ~22 dB under it, only ~5 dB above the noise floor.
   - Sound: unvoiced and noise-like (spectral flatness ~0.35 vs ~0.15 for speech; no pitch).
   - Length: 0.2–1.3 s, median ~0.55 s for the whole gap he removed (speech end to speech start).
   - What goes: any gap between two speech runs (30 ms RMS above speech median − 16 dB) that lasts >= 0.45 s, or
     >= 0.25 s with >= 0.1 s of breath noise in it. Shorter gaps stay (they are the rhythm of the phrase).
   - Where to cut: keep ~0.08 s after the last speech frame and ~0.05 s before the next one; the whole gap between
     goes, so no breath sound is left on either side.
   The detector matched Lorenzo's hand cuts at precision 0.70 / recall 0.71 (frame level) and landed within 1 s of
   his total length; it is a first pass, he still reviews. It removes no words: lead-ins are the rule above.
7. **Verify.** Assemble the cut audio with ffmpeg, re-transcribe it and read it against the script clip by clip.
   This catches clipped words, leftover stumbles and duplicates.
8. **Build the sequence.** `make_xml.py cuts.json out.xml "<ep> - CORTE v1"` (cuts.json: `[{file, in, out, label}]`)
   → `import_fcp_xml` → `check_offline_media` → `set_active_sequence`.
   Faster with mixed frame rates (iPhone 30 + 60 fps in a 29.97 sequence): `duplicate_sequence` of the user's raw
   sequence with `clearContents: true`, then ONE `add_to_timeline_batch` with source in/out and times quantized to the
   sequence frame (in/out = round(t·fps)/fps, timeline time = running sum of frame counts). Then list the track and
   close any 1-frame gap (`trim_clip` duration +1 frame on video AND audio).
9. **CHECKPOINT 1.** Leave the vinheta and music to the user. Hand over a notes file listing each line's source take
   and the weakest choices.

## After the user's re-edit
Read their sequence with `pp_seq.py <prproj or autosave> "<seq name>"` and compare it with yours (`edges.py`). Log
every systematic difference as a rule.

## Premiere layout the user ends up with
- V1 interview (jump cuts every 2–7 s).
- V2 adjustment layer (grade) and the Vinheta ("Vinheta BRASA Ensina.mov") after the cold-open hook (~0:26–0:30)
  and at the very end.
- A1 voice. A2 vinheta audio (−10 dB). A3 music: a calmer intro under the cold open (~−25 dB), then the main bed
  "ES_Radar Focus - Blue Saga" (~−22 dB).
