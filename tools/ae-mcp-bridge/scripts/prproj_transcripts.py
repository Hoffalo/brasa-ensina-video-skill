# Pulls every Text-panel transcript out of a .prproj (gzip XML; each transcript is a base64 FlatBuffer in
# <TranscriptData>) and writes them as seq_<n>.json: [{start, duration, words:[{text,start,duration,...}]}] in seconds.
# Premiere's scripting API cannot read or write transcripts, so this is the only way to get at them.
# Empty words are speech the recogniser could not read (shown as [...] in Premiere): fill them when correcting.
# Usage: python3 prproj_transcripts.py project.prproj outdir
import base64, gzip, json, re, struct, sys

TICKS = 254016000000
xml = gzip.open(sys.argv[1]).read().decode("utf-8")
for n, m in enumerate(re.finditer(r'<TranscriptData Encoding="base64"[^>]*>([^<]+)</TranscriptData>', xml)):
    b = base64.b64decode(m.group(1))
    u32 = lambda o: struct.unpack_from("<I", b, o)[0]
    i32 = lambda o: struct.unpack_from("<i", b, o)[0]
    u16 = lambda o: struct.unpack_from("<H", b, o)[0]
    i64 = lambda o: struct.unpack_from("<q", b, o)[0]

    def fields(o):
        vt = o - i32(o); n_f = (u16(vt) - 4) // 2
        return {f: o + u16(vt + 4 + 2 * f) for f in range(n_f) if u16(vt + 4 + 2 * f)}

    def string(o):
        r = o + u32(o); return b[r + 4:r + 4 + u32(r)].decode()

    def vector(o):
        r = o + u32(o); return [r + 4 + 4 * k + u32(r + 4 + 4 * k) for k in range(u32(r))]

    doc = fields(u32(0))[0]; doc += u32(doc)
    segs = []
    for sg in vector(fields(doc)[0]):
        f = fields(sg); words = []
        for w in (vector(f[3]) if 3 in f else []):
            g = fields(w)
            words.append({"text": string(g[2]), "start": i64(g[0]) / TICKS if 0 in g else 0.0,
                          "duration": i64(g[1]) / TICKS if 1 in g else 0.0})
        segs.append({"start": i64(f[0]) / TICKS if 0 in f else 0.0, "duration": i64(f[1]) / TICKS if 1 in f else 0.0, "words": words})
    segs.sort(key=lambda s: s["start"])
    out = f"{sys.argv[2]}/seq_{n}.json"
    json.dump(segs, open(out, "w", encoding="utf-8"), ensure_ascii=False)
    end = segs[-1]["start"] + segs[-1]["duration"] if segs else 0
    print(out, len(segs), "segments, ends at %.1f s:" % end, " ".join(w["text"] for w in segs[0]["words"][:12]) if segs else "")
