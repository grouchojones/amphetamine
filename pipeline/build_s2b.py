"""Scene 2b cue list: Man and Woman from one exchange take (every turn in the right voice), the Ghost's lines single-voice:
for each, the take nearest S2-06 ('no rain falling'), and for yes/no questions only among takes whose pitch truly rises (2 to 12 st).
    python pipeline/build_s2b.py --x takes/2026-12-02-s2b-x/X-t03.wav --out direction/scene2b-cues.json   (2b: the defaults)
    python pipeline/build_s2b.py --x takes/2026-12-02-s2c-x/X-t02.wav --out direction/scene2c-cues.json --prefix s2c --units 01,03 --question 01,03 --before .6,.5 --doof doof_under --bed-offset 100 --tail 3.5 --ghost-away --lead 3 --asr-question
"""
import argparse, glob, json
from pathlib import Path
import numpy as np
from pick_like import feat
from rise import rise
ap = argparse.ArgumentParser(); ap.add_argument("--x", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--prefix", default="s2b", help="Ghost takes are takes/2026-12-02-<prefix>-[ghn]<unit>/")
ap.add_argument("--units", default="01,03,05,07,09,11"); ap.add_argument("--question", default="03,05,07,09,11", help="yes/no questions: only takes that rise")
ap.add_argument("--before", default=".72,.67,.62,.58,.54,.5", help="seconds before each Ghost line")
ap.add_argument("--doof", default="doof", help="doof: rises then settles (2b's entrance of the beat); doof_under: already settled")
ap.add_argument("--bed-offset", type=float, default=30.0); ap.add_argument("--tail", type=float, default=3.0); ap.add_argument("--ghost-away", action="store_true", help="Ghost speaks over his shoulder")
ap.add_argument("--lead", type=float, default=7.0); ap.add_argument("--asr-question", action="store_true", help="questions must also be heard as questions by the transcriber (asr.json text ends in ?)")
ap.add_argument("--source", default=None); a = ap.parse_args(); UNITS = a.units.split(",")
REF = "takes/2026-12-02-s2a-c06/S2-06-t01.wav"; R = feat(REF)
QUESTION = set(a.question.split(","))   # 2b: 09 too (director 2026-12-02: a genuine, almost naive question)
dist = lambda F: abs(F["v"] - R["v"]) / .1 + abs(12 * np.log2(max(F["f0"], 50) / R["f0"])) / 1.5 + abs(F["tilt"] - R["tilt"]) / 2
picks = {}
for u in UNITS:
    rows = []
    for f in glob.glob(f"takes/2026-12-02-{a.prefix}-[ghn]{u}/*.wav"):
        r, _ = rise(f)
        if u in QUESTION and (r is None or not 2 <= r <= 12): continue
        if u in QUESTION and a.asr_question:
            A = Path(f).parent / "asr.json"
            if not A.exists() or not json.loads(A.read_text(encoding="utf-8"))["results"][Path(f).name]["text"].strip().endswith("?"): continue
        F = feat(f); rows.append((dist(F), Path(f).as_posix(), r, F))
    rows.sort(key=lambda q: q[0]); d, f, r, F = rows[0]
    picks[u] = {"file": f, "distance": round(d, 2), "end_rise_st": r, "level": round(-23 + (R["lufs"] - R["act"]) - (F["lufs"] - F["act"]), 1), "candidates": len(rows)}
    print(u, picks[u])
xd = Path(a.x).parent; xf = Path(a.x).name; T = json.loads((xd / "who-voice.json").read_text(encoding="utf-8"))[xf]
man = json.loads((xd / "manifest.json").read_text(encoding="utf-8")); turns = man["turns"]
assert all(r["heard"] == r["want"] for r, (v, _) in zip(T, turns) if v != "G"), "a Man or Woman turn is in the wrong voice"
GAP = .45; cues = [["sfx", "doof", -6.5, -25] if a.doof == "doof" else ["sfx", "doof_under", -6.5, -32]]; gi = iter(UNITS)
BEFORE_G = iter(float(q) for q in a.before.split(","))   # director: the Ghost answers a whisker too fast, but keep his reactions speeding up
for r, (v, _) in zip(T, turns):  # _ is the sent turn text
    if v == "G":
        if len(cues) > 1: cues[-1][-1 if cues[-1][0] == "X" else 2] = next(BEFORE_G)
        else: next(BEFORE_G)
        p = picks[next(gi)]; cues.append(["G", p["file"], GAP, p["level"]])
    else:
        if "speed of light" in _: cues.append(["W", "takes/2026-12-02-s2b-woman-laugh/WL-t04.wav", .12, -24.0])   # '(Laughing, not kindly.)': single-voice, the take has none
        t0, t1 = r["t"]; cues.append(["X", Path(a.x).as_posix(), [[v, round(max(0, t0 - .12), 2), round(t1 + .18, 2)]], GAP])
SRC = a.source or ("Scene 2b (doof-doof), script/Amphetamine v4.txt [TAKE] 247 to the [TAKE] before 'The GHOST stares out the window'. Man and Woman from one exchange take, each turn cut out and run with even gaps; the Ghost single-voice (build_s2b.py). The doof-doof stands in for the bed's distant music and bass.")
C = {"_source": SRC,
     "lead": a.lead, "tail": a.tail, "gain": 0.79, "ambience": "takes/2026-11-30-ambience-c", "bed_offset": a.bed_offset, "ghost_room": 1.0, "ghost_away": a.ghost_away, "mute_bed": ["music", "bass"],
     "levels": {"G": -23.0, "W": -18.6, "M": -16.7, "X": -16.9}, "cues": cues, "ghost_picks": picks}
Path(a.out).write_text(json.dumps(C, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"); print(len(cues), "cues")
