# Step-3 planner for Trilhas GG "videoaula organizacao" (art-builder comps, blue theme). Template: plan_bolsas.py +
# plan_oa_art.py. Events come from the ART configs (art_T*.json), not a keyframe dump, because the builder knows every cue.
# Rules (sfx-transitions.md): game sounds for graphics, one woosh per camera move, G0 = sword in + click at end - 0.317,
# CRT TR + cut glitch at every comp edge (not cards, not vinheta-covered), every other SFX plays to its audible end.
# Usage: python3 plan_trilhas_org.py <dir with art_T*.json> <ids.json> <out.json>
import json, sys

CFG_DIR, IDS, OUT = sys.argv[1:4]
ID = json.load(open(IDS, encoding="utf-8"))

COMPS = {"T1": "T1 tres pilares", "T2": "T2 time-blocking", "T3": "T3 matriz", "T4": "T4 kanban",
         "T5": "T5 da meta a tarefa", "T6": "T6 alinhamento de escopo"}
# visits on "videoaula organizacao - CORTE v1": (comp, seqIn, seqOut, compIn)
SEG = [("T1", 12.90, 35.90, 0), ("T2", 61.60, 75.40, 0), ("T2", 87.30, 107.00, 25.70),
       ("T3", 125.40, 145.60, 0), ("T3", 150.30, 166.50, 24.90), ("T4", 205.40, 218.60, 0),
       ("T5", 254.50, 270.30, 0), ("T5", 276.80, 306.00, 22.30),
       ("T6", 349.40, 370.00, 0), ("T6", 378.40, 388.00, 29.00), ("T6", 396.60, 406.60, 47.20)]
CARDS = [("G0 planeje a semana", 49.40, 53.60), ("G0 vitoria rapida", 187.50, 190.00),
         ("G0 questione o gestor", 196.30, 200.40), ("G0 max 3 em andamento", 230.00, 234.00),
         ("G0 identifique gargalos", 323.60, 326.80), ("G0 evite o retrabalho", 343.80, 346.80)]
NEG_CARDS = []                       # negative points get the Fail jingle instead of the sword
# the one camera move per comp (title shot -> composition), as reported by art.jsx
MOVE = {"T1": (3.09, 3.79), "T2": (4.67, 5.37), "T3": (2.10, 2.80), "T4": (8.56, 9.26), "T5": (1.43, 2.13), "T6": (2.12, 2.82)}
POS_ITEMS = ["Vitórias rápidas"]     # the key quadrant of the matrix: a positive value
VINHETA = [(4.83, 10.57), (429.88, 435.63)]

GFX_V, TR_V = 2, 3                   # V3 graphics, V4 CRT TRs (0-based)
SFX_TRACKS = [2]                     # A3 only holds the vinheta sound: reuse it first, then add A4+
SFX_BUSY = {2: VINHETA}
TRS = [("03", 0.4), ("07", 0.72), ("11", 0.96), ("02", 0.4), ("08", 0.72), ("13", 0.96), ("05", 0.4), ("10", 0.72),
       ("14", 0.96), ("01", 0.4), ("06", 0.72), ("12", 0.96), ("04", 0.4), ("09", 0.72), ("15", 0.96)]
FILE = {"MUS18": "ES_User Interface, Alert, Computer, Jingle, Musical 18 - Epidemic Sound.mp3",
        "CLICK": "ES_User Interface, Click, Button, Press, Click, Video Game, Variations - Epidemic Sound.mp3",
        "RETRO": "ES_User Interface, Motion, Motion, Game, Jingle, Event, Retro - Epidemic Sound.mp3",
        "POS": "ES_Games, Video, Event, Collect Item, Digital Jingle - Epidemic Sound.mp3",
        "HIT": "anime sword hit.wav", "W_CAR": "car pass woosh.mp3",
        "W_SWL": "517877__the_real_not_important__swoosh_low.mp3", "GL1": "glitch 2.mp3", "GL2": "glitches 1.mp3"}
# audible length of the first sound in each file (sfx-lengths.tsv)
TAIL = {"MUS18": 1.1, "RETRO": 0.6, "CLICK": 0.5, "POS": 1.4, "HIT": 1.6, "W_CAR": 1.6, "W_SWL": 0.65}
VAR = {"RETRO": [0, 1.23, 2.45, 3.66], "CLICK": [0, 0.58, 1.17]}
PEAK = {"W_CAR": 0.8, "W_SWL": 0.15}
PRI = {"POS": 9, "MUS18": 8, "RETRO": 7, "CLICK": 3}


def comp_events(key):
    """(comp time, sfx key, label) for every animation the builder keys in one comp."""
    c = json.load(open(f"{CFG_DIR}/art_{key}.json", encoding="utf-8"))
    m0, m1 = MOVE[key]
    ev = [(0.15, "MUS18", "title")]
    if c.get("sub"):
        ev.append((0.5, "CLICK", "subtitle"))
    w = "W_SWL" if m1 - m0 < 0.65 else "W_CAR"
    ev.append((round((m0 + m1) / 2 - PEAK[w], 3), w, "camera move"))
    # the side visual slides in WITH the move: it still gets its own sound (things that appear during a move do)
    ev.append((m0 + 0.1, "CLICK", "visual in"))
    for it in c["items"]:
        positive = any(it["text"].startswith(p) for p in POS_ITEMS)
        ev.append((max(it["t"], m0), "POS" if positive else "RETRO", "item " + it["text"][:18]))
        for ln in it.get("lines", []):
            if ln["t"] > it["t"] + 0.3:
                ev.append((ln["t"], "CLICK", "line " + ln["text"][:16]))
    # check ticks, trail stations, flag and matrix quadrants land on their item cue: the item's jingle covers them
    return ev


def to_sequence(key, t, tail):
    out = []
    for (k, a, b, src) in SEG:
        if k == key:
            st = a + (t - src)
            if a - 0.01 <= st <= b - tail:
                out.append(round(st, 3))
    return out


events = []
for key in COMPS:
    for t, sfx, label in comp_events(key):
        is_move = sfx.startswith("W_")
        for st in to_sequence(key, t, 0 if is_move else 0.25):
            events.append({"time": st, "key": sfx, "label": f"{key} {label}", "cat": "MOVE" if is_move else "GFX"})
for name, a, b in CARDS:
    events.append({"time": a, "key": "FAIL" if name in NEG_CARDS else "HIT", "label": name + " in", "cat": "CARD"})
    events.append({"time": round(b - 0.317, 3), "key": "CLICK", "label": name + " out (preset start)", "cat": "CARD"})

events.sort(key=lambda e: e["time"])
keep = []
for e in events:
    if e["cat"] != "GFX":
        keep.append(e)
        continue
    clash = [k for k in keep if k["cat"] == "GFX" and (abs(k["time"] - e["time"]) < 0.15 or
                                                        (k["key"] == e["key"] and abs(k["time"] - e["time"]) < 0.35))]
    if clash:
        if PRI[e["key"]] > PRI[clash[0]["key"]]:
            keep.remove(clash[0])
            keep.append(e)
        continue
    keep.append(e)

# CRT transition at every comp edge (cards use presets; vinheta-covered edges skipped)
edges = sorted({x for (_, a, b, _) in SEG for x in (a, b)})
edges = [x for x in edges if not any(v0 - 0.05 <= x <= v1 + 0.05 for v0, v1 in VINHETA)]
transitions = []
for i, x in enumerate(edges):
    num, length = TRS[i % len(TRS)]
    start = round(x - length * 0.4, 3)
    transitions.append({"time": start, "name": num, "len": length})
    keep.append({"time": start, "key": "GL1" if i % 2 == 0 else "GL2", "len": length, "label": "glitch TR" + num, "cat": "TR"})

keep.sort(key=lambda e: e["time"])
used = {}
for e in keep:
    if e["cat"] != "TR":
        e["len"] = TAIL[e["key"]]
    v = VAR.get(e["key"])
    if v:
        i = used.get(e["key"], 0)
        used[e["key"]] = i + 1
        e["in"] = v[i % len(v)]
    else:
        e["in"] = 0

# greedy stacking; A3 only where the vinheta sound is not playing; every SFX keeps its full tail
tracks = {t: list(SFX_BUSY.get(t, [])) for t in SFX_TRACKS}
def free(t, a, b):
    return all(b <= x0 or a >= x1 for x0, x1 in tracks[t])
next_track = max(SFX_TRACKS) + 1
for e in keep:
    a, b = e["time"], e["time"] + e["len"] + 0.02
    for t in sorted(tracks):
        if free(t, a, b):
            break
    else:
        t = next_track
        tracks[t] = []
        next_track += 1
    tracks[t].append((a, b))
    e["track"] = t

vbatch = [{"projectItemId": ID[COMPS[k] + "/graphics.aep"], "trackIndex": GFX_V, "time": a, "linkAudio": False,
           "sourceInPoint": s, "sourceOutPoint": round(s + (b - a), 3)} for (k, a, b, s) in SEG]
vbatch += [{"projectItemId": ID[n + "/graphics.aep"], "trackIndex": GFX_V, "time": a, "linkAudio": False,
            "sourceInPoint": 0, "sourceOutPoint": round(b - a, 3)} for (n, a, b) in CARDS]
vbatch += [{"projectItemId": ID[p["name"] + " TR.mp4"], "trackIndex": TR_V, "time": p["time"], "linkAudio": False,
            "sourceInPoint": 0, "sourceOutPoint": p["len"]} for p in transitions]
abatch = [{"projectItemId": ID[FILE[e["key"]]], "trackIndex": e["track"], "time": e["time"], "linkAudio": False,
           "sourceInPoint": e["in"], "sourceOutPoint": round(e["in"] + e["len"], 3)} for e in keep]
json.dump({"vbatch": vbatch, "abatch": abatch, "sfx": keep, "tracks_needed": max(tracks) + 1,
           "cards": [c[1:] for c in CARDS], "trs": transitions}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
import collections
print(len(vbatch), "video,", len(abatch), "sfx, audio tracks needed:", max(tracks) + 1, collections.Counter(e["key"] for e in keep))
