# Step-3 planner for the Trilhas GG videoaulas (art-builder comps, blue theme). Generic version of
# plan_trilhas_org.py: everything episode-specific comes from the plan JSON written while building the graphics.
# Events come from the ART configs, not a keyframe dump, because the builder knows every cue.
# Rules (sfx-transitions.md): game sounds for graphics, one woosh per camera move, G0 = sword in + click at end - 0.317,
# CRT TR + cut glitch at every comp edge (not cards, not vinheta-covered), every other SFX plays to its audible end.
#
# Usage: python3 plan_trilhas.py plan.json ids.json out.json
# plan.json: {
#   "cfgs": [art config with comp-time cues], "seg": [[comp, seqIn, seqOut, compIn]], "g0": [[name, text, seqIn, seqOut]],
#   "vinheta": [[a, b]], "gfx_v": 1, "tr_v": 2, "sfx_tracks": [1, 3], "busy": {"1": [[a, b]]},
#   "pos_items": ["..."], "neg_cards": ["..."] }
# ids.json: project item name -> nodeId ("<comp>/graphics.aep", "NN TR.mp4", sfx file names).
import collections, json, sys

PLAN, IDS, OUT = sys.argv[1:4]
P = json.load(open(PLAN, encoding="utf-8"))
ID = json.load(open(IDS, encoding="utf-8"))

TRS = [("03", 0.4), ("07", 0.72), ("11", 0.96), ("02", 0.4), ("08", 0.72), ("13", 0.96), ("05", 0.4), ("10", 0.72),
       ("14", 0.96), ("01", 0.4), ("06", 0.72), ("12", 0.96), ("04", 0.4), ("09", 0.72), ("15", 0.96)]
FILE = {"MUS18": "ES_User Interface, Alert, Computer, Jingle, Musical 18 - Epidemic Sound.mp3",
        "CLICK": "ES_User Interface, Click, Button, Press, Click, Video Game, Variations - Epidemic Sound.mp3",
        "RETRO": "ES_User Interface, Motion, Motion, Game, Jingle, Event, Retro - Epidemic Sound.mp3",
        "POS": "ES_Games, Video, Event, Collect Item, Digital Jingle - Epidemic Sound.mp3",
        "FAIL": "ES_Games, Video, Event, Collect Item, Digital Jingle, Fail - Epidemic Sound.mp3",
        "HIT": "anime sword hit.wav", "W_CAR": "car pass woosh.mp3",
        "W_SWL": "517877__the_real_not_important__swoosh_low.mp3", "GL1": "glitch 2.mp3", "GL2": "glitches 1.mp3"}
TAIL = {"MUS18": 1.1, "RETRO": 0.6, "CLICK": 0.5, "POS": 1.4, "FAIL": 2.8, "HIT": 1.6, "W_CAR": 1.65, "W_SWL": 0.65}   # sfx-lengths.tsv
VAR = {"RETRO": [0, 1.23, 2.45, 3.66], "CLICK": [0, 0.58, 1.17]}
PEAK = {"W_CAR": 0.8, "W_SWL": 0.15}
PRI = {"POS": 9, "MUS18": 8, "RETRO": 7, "CLICK": 3}
SMOOTH_OUT_S = 0.317          # the Smooth Out preset is anchored to the clip end


def comp_events(cfg):
    """(comp time, sfx key, label) for every animation the art builder keys in one comp."""
    move = cfg["shots"][1] if len(cfg.get("shots", [])) > 1 else None
    ev = [(0.15, "MUS18", "title")]
    if cfg.get("sub"):
        ev.append((0.5, "CLICK", "subtitle"))
    if move:
        m0, m1 = move["m0"], move["m1"]
        woosh = "W_SWL" if m1 - m0 < 0.65 else "W_CAR"
        ev.append((round((m0 + m1) / 2 - PEAK[woosh], 3), woosh, "camera move"))
        ev.append((m0 + 0.1, "CLICK", "visual in"))        # the side visual slides in WITH the move
    first = move["m0"] if move else 0
    for it in cfg["items"]:
        positive = any(it["text"].startswith(p) for p in P.get("pos_items", []))
        ev.append((max(it["t"], first), "POS" if positive else "RETRO", "item " + it["text"][:18]))
        for ln in it.get("lines", []):
            if ln["t"] > it["t"] + 0.3:
                ev.append((ln["t"], "CLICK", "line " + ln["text"][:16]))
    # check ticks, trail stations, flag and matrix quadrants land on their item cue: the item's jingle covers them
    return ev


def to_sequence(comp, t, tail):
    out = []
    for (c, a, b, src) in P["seg"]:
        if c == comp:
            st = a + (t - src)
            if a - 0.01 <= st <= b - tail:
                out.append(round(st, 3))
    return out


events = []
for cfg in P["cfgs"]:
    for t, sfx, label in comp_events(cfg):
        is_move = sfx.startswith("W_")
        for st in to_sequence(cfg["comp"], t, 0 if is_move else 0.25):
            events.append({"time": st, "key": sfx, "label": cfg["comp"][:3] + " " + label, "cat": "MOVE" if is_move else "GFX"})
for name, _text, a, b in P["g0"]:
    events.append({"time": a, "key": "FAIL" if name in P.get("neg_cards", []) else "HIT", "label": name + " in", "cat": "CARD"})
    events.append({"time": round(b - SMOOTH_OUT_S, 3), "key": "CLICK", "label": name + " out (preset start)", "cat": "CARD"})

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

# CRT transition at every comp edge (G0 cards use presets; vinheta-covered edges skipped)
vinheta = P.get("vinheta", [])
edges = sorted({x for (_, a, b, _) in P["seg"] for x in (a, b)})
edges = [x for x in edges if not any(v0 - 0.05 <= x <= v1 + 0.05 for v0, v1 in vinheta)]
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
    variants = VAR.get(e["key"])
    if variants:
        i = used.get(e["key"], 0)
        used[e["key"]] = i + 1
        e["in"] = variants[i % len(variants)]
    else:
        e["in"] = 0

# greedy stacking on the free audio tracks first (e.g. the one that only holds the vinheta sound), then new ones
tracks = {t: [tuple(x) for x in P.get("busy", {}).get(str(t), [])] for t in P["sfx_tracks"]}
next_track = P.get("first_new_track", max(P["sfx_tracks"]) + 1)
for e in keep:
    a, b = e["time"], e["time"] + e["len"] + 0.02
    for t in sorted(tracks):
        if all(b <= x0 or a >= x1 for x0, x1 in tracks[t]):
            break
    else:
        t = next_track
        tracks[t] = []
        next_track += 1
    tracks[t].append((a, b))
    e["track"] = t

vbatch = [{"projectItemId": ID[c + "/graphics.aep"], "trackIndex": P["gfx_v"], "time": a, "linkAudio": False,
           "sourceInPoint": s, "sourceOutPoint": round(s + (b - a), 3)} for (c, a, b, s) in P["seg"]]
vbatch += [{"projectItemId": ID[n + "/graphics.aep"], "trackIndex": P["gfx_v"], "time": a, "linkAudio": False,
            "sourceInPoint": 0, "sourceOutPoint": round(b - a, 3)} for (n, _t, a, b) in P["g0"]]
vbatch += [{"projectItemId": ID[p["name"] + " TR.mp4"], "trackIndex": P["tr_v"], "time": p["time"], "linkAudio": False,
            "sourceInPoint": 0, "sourceOutPoint": p["len"]} for p in transitions]
abatch = [{"projectItemId": ID[FILE[e["key"]]], "trackIndex": e["track"], "time": e["time"], "linkAudio": False,
           "sourceInPoint": e["in"], "sourceOutPoint": round(e["in"] + e["len"], 3)} for e in keep]
json.dump({"vbatch": vbatch, "abatch": abatch, "sfx": keep, "tracks_used": sorted(tracks), "trs": transitions},
          open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(vbatch), "video,", len(abatch), "sfx, audio tracks used:", sorted(tracks), collections.Counter(e["key"] for e in keep))
