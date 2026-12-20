# Builds a Premiere .prtranscript (Text panel > Transcript > Import) from the sequence transcript pulled out of the
# .prproj (seq.json: segments with word timings) and the corrected text per segment. Words that match keep their
# own timing; replaced or inserted words share the time of the span they replace, split by character length.
# Usage: python3 build_prtranscript.py seq.json corrected.py out.prtranscript out.srt
# Also writes out.json (caption blocks for mk_captions.jsx, the styled burned-in captions in AE).
import difflib, json, re, sys, runpy, uuid

seq = json.load(open(sys.argv[1], encoding="utf-8"))
corr = runpy.run_path(sys.argv[2])["SEGMENTS"]
assert len(seq) == len(corr), (len(seq), len(corr))
SPEAKER = str(uuid.uuid4())


def norm(t):
    return re.sub(r"[^\wà-ú]", "", t.lower())


def retime(orig, new_tokens):
    """orig: list of {text,start,duration}; returns new token dicts with timings."""
    a = [norm(w["text"]) or "\u2205" for w in orig]
    b = [norm(t) for t in new_tokens]
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            for k in range(i2 - i1):
                w = orig[i1 + k]
                out.append((new_tokens[j1 + k], w["start"], w["duration"]))
        elif op in ("replace", "insert"):
            if i2 > i1:
                t0 = orig[i1]["start"]
                t1 = orig[i2 - 1]["start"] + orig[i2 - 1]["duration"]
            else:   # pure insert: squeeze between neighbours
                prev = orig[i1 - 1] if i1 > 0 else None
                nxt = orig[i1] if i1 < len(orig) else None
                t0 = prev["start"] + prev["duration"] if prev else (nxt["start"] - 0.1)
                t1 = nxt["start"] if nxt else t0 + 0.2
                if t1 - t0 < 0.08:
                    t1 = t0 + 0.08
            span = new_tokens[j1:j2]
            total = sum(max(len(t), 1) for t in span)
            t = t0
            for tok in span:
                d = (t1 - t0) * max(len(tok), 1) / total
                out.append((tok, t, d))
                t += d
        # "delete": the word goes away (e.g. an inaudible placeholder that stays unknown)
    return out


segments, cues = [], []
for sg, text in zip(seq, corr):
    toks = text.split()
    words = retime(sg["words"], toks)
    segments.append({
        "duration": sg["duration"], "language": "pt-pt", "speaker": SPEAKER, "start": sg["start"],
        "words": [{"confidence": 1, "duration": round(d, 4), "eos": bool(re.search(r"[.!?:]$", t)),
                   "start": round(s, 4), "tags": [], "text": t, "type": "word"} for t, s, d in words]})
    cues.extend(words)

json.dump({"language": "pt-pt", "segments": segments, "speakers": [{"id": SPEAKER, "name": "Apresentadora"}]},
          open(sys.argv[3], "w", encoding="utf-8"), ensure_ascii=False)


# captions (SRT): up to 2 lines x 42 chars, break at sentence ends and long pauses
def ts(x):
    h, r = divmod(x, 3600); m, s = divmod(r, 60)
    return "%02d:%02d:%02d,%03d" % (h, m, int(s), round((s - int(s)) * 1000) % 1000)


MAX = 84          # two lines of 42
BREAK_BEFORE = {"e", "que", "com", "para", "mas", "ou", "quando", "porque", "se", "como", "onde", "então", "até", "sem"}
NO_END = {"o", "a", "os", "as", "de", "da", "do", "das", "dos", "seu", "sua", "seus", "suas", "um", "uma", "no", "na",
          "em", "à", "ao", "e", "que", "com", "para", "por", "pelo", "pela", "nos", "nas"}


def text_of(ws):
    return " ".join(w[0] for w in ws)


blocks, cur = [], []
for t, st, d in cues:
    gap = st - (cur[-1][1] + cur[-1][2]) if cur else 0
    if cur and (len(text_of(cur + [(t,)])) > MAX or gap > 0.6):
        # break at the last clause end inside the block when there is one past a third of it, so a caption never
        # stops in the middle of "gerenciar seus | prazos"
        cut = None
        for k in range(len(cur) - 1, 0, -1):    # 1st choice: a clause end
            if re.search(r"[,;:.!?]$", cur[k - 1][0]) and len(text_of(cur[:k])) > MAX / 3:
                cut = k; break
        if cut is None:                          # 2nd: before a conjunction, never after an article/preposition
            for k in range(len(cur) - 1, 0, -1):
                if (cur[k][0].lower() in BREAK_BEFORE and cur[k - 1][0].lower() not in NO_END
                        and len(text_of(cur[:k])) > MAX / 3):
                    cut = k; break
        if cut and gap <= 0.6:
            blocks.append(cur[:cut]); cur = cur[cut:]
        else:
            blocks.append(cur); cur = []
    cur.append((t, st, d))
    if re.search(r"[.!?]$", t) and len(text_of(cur)) > 30:
        blocks.append(cur); cur = []
if cur:
    blocks.append(cur)
ae = []
with open(sys.argv[4], "w", encoding="utf-8") as f:
    for n, b in enumerate(blocks, 1):
        line = " ".join(x[0] for x in b)
        if len(line) > 42:   # two balanced lines
            words = line.split(); best = None
            for k in range(1, len(words)):
                l1, l2 = " ".join(words[:k]), " ".join(words[k:])
                score = (abs(len(l1) - len(l2)) + (0 if len(l1) <= 42 and len(l2) <= 42 else 1000)
                         + (25 if words[k - 1].lower() in NO_END else 0) - (12 if re.search(r"[,;:.!?]$", words[k - 1]) else 0))
                best = min(best or (score, l1, l2), (score, l1, l2))
            line = best[1] + "\n" + best[2]
        end = b[-1][1] + b[-1][2]
        if n < len(blocks):
            end = min(end + 0.3, blocks[n][0][1])
        f.write(f"{n}\n{ts(b[0][1])} --> {ts(end)}\n{line}\n\n")
        ae.append({"t0": round(b[0][1], 3), "t1": round(end, 3), "lines": line.split("\n")})
json.dump(ae, open(sys.argv[4].rsplit(".", 1)[0] + ".json", "w", encoding="utf-8"), ensure_ascii=True)
print(len(segments), "segments,", len(cues), "words,", len(blocks), "caption blocks")
