"""Append the doof-doof sections (2b, 2c, 2d, ...) to the running stitch with ONE continuous doof-doof under all of them.
Each section's own doof (its stem-sfx.wav, which holds only the doof) is taken out of its scene.wav, the sections are joined
with bed overlaps as append.py does, and the beat is laid once from 2b's start, so it runs on through the join without
two beat grids clashing. The 2b part is the same sound as the locked 2b (same seed, level and envelope); it only ends later.
    python pipeline/stitch_doof.py takes/<stitch>/continuous.wav takes/2026-12-02-s2b-mix-d takes/2026-12-02-s2c-mix-d takes/2026-12-03-s2d-mix-h --label stitch-j
The first section must be the one where the doof enters (cue "doof"); the rest carry "doof_under" at its settled level.
"""
import argparse, datetime, hashlib, json
from pathlib import Path
import numpy as np, soundfile as sf
import sfx
ROOT = Path(__file__).resolve().parent.parent; sr = 44100
ap = argparse.ArgumentParser(); ap.add_argument("base"); ap.add_argument("sections", nargs="+")
ap.add_argument("--overlap", type=float, default=2.0, help="bed overlap at every join"); ap.add_argument("--label", required=True); a = ap.parse_args()
J = lambda p: json.loads((ROOT / p / "manifest.json").read_text(encoding="utf-8")); H = lambda p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
A, _ = sf.read(ROOT / a.base)
import thunder
KW = lambda c: c[4] if len(c) > 4 else {}
KEEP = {"siren_pass": lambda c: sfx.siren_pass(sr, c[3], **KW(c)), "buzz": lambda c: sfx.buzz(sr, c[3]),
        "roll": lambda c: thunder.roll(sr, c[3], **KW(c)), "boom": lambda c: thunder.boom(sr, c[3], **KW(c)), "click": lambda c: sfx.click(sr, c[3]), "door_slam": lambda c: sfx.door_slam(sr, c[3]), "heaven_door": lambda c: sfx.heaven_door(sr, c[3]), "sirens_arrive": lambda c: sfx.sirens_arrive(sr, c[3], **KW(c)), "car_doors": lambda c: sfx.car_doors(sr, c[3], **KW(c))}   # other sfx a section may carry, re-made exactly
def nodoof(d):
    m = J(d); cs = [s["cue"] for s in m["sfx"]]; assert cs[0] in ("doof", "doof_under") and cs.count("doof") + cs.count("doof_under") == 1 and all(c in KEEP for c in cs[1:]), "stem-sfx: the doof plus only sfx in KEEP"
    x, _ = sf.read(ROOT / d / "scene.wav"); s, _ = sf.read(ROOT / d / "stem-sfx.wav"); y = x - s
    cue = {c[1]: c for c in m["cues"]["cues"] if c[0] == "sfx"}
    for p in m["sfx"][1:]:   # the stem held these too: put them back (synthesised, so identical to the mix's: residual -95 dB on 2j)
        z = KEEP[p["cue"]](cue[p["cue"]]) * m["final_gain"]; i = int(p["at_s"] * sr); j0 = max(0, -i); i = max(i, 0); k = max(0, min(len(z) - j0, len(y) - i)); y[i:i + k] += z[j0:j0 + k]
    return y, m
S = [nodoof(d) for d in a.sections]; mb = S[0][1]
assert mb["sfx"][0]["cue"] == "doof" and mb["cues"]["cues"][0][3] == -25 and all(m["cues"]["cues"][0][3] == -32 for _, m in S[1:])   # first: -25 at full, settles 7 dB; the rest: the settled level
assert all(abs(m["final_gain"] - mb["final_gain"]) < 1e-6 for _, m in S)
pos = []; at = len(A)
for x, _ in S: at -= int(round(a.overlap * sr)); pos.append(at); at += len(x)
n = at; y = np.zeros((n, 2)); y[:len(A)] += A
for (x, _), p in zip(S, pos): y[p:p + len(x)] += x
pb = pos[0]; d0 = pb + int(mb["sfx"][0]["at_s"] * sr); D = sfx.doof(sr, -25, seconds=(n - d0) / sr) * mb["final_gain"]; ml = S[-1][1]; dc = [c for c in ml["cues"]["cues"] if c[0] == "sfx" and c[1] == "doof_under"][0]
if len(dc) > 4 and "cut" in dc[4]:   # 2n, the raid: the one continuous beat stops dead where the last section's did
    D = D.copy(); i = pos[-1] + int((ml["sfx"][0]["at_s"] + dc[4]["cut"]) * sr) - d0; r = int(.003 * sr); D[i:i + r] *= np.linspace(1, 0, r)[:, None]; D[i + r:] = 0
y[d0:d0 + len(D)] += D[:n - d0]
pk = float(np.abs(y).max()); g = min(1, .97 / pk); y *= g
out = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"; out.mkdir(exist_ok=False); sf.write(out / "continuous.wav", y, sr, subtype="PCM_16")
ins = [a.base] + [f"{d}/{k}" for d in a.sections for k in ("scene.wav", "stem-sfx.wav")]
(out / "manifest.json").write_text(json.dumps({"run": out.name, "tool": "pipeline/stitch_doof.py", "tool_sha256": H("pipeline/stitch_doof.py"), "sfx_sha256": H("pipeline/sfx.py"), "args": vars(a),
    "inputs": {p: H(p) for p in ins}, "sections_at_s": {d: round(p / sr, 2) for d, p in zip(a.sections, pos)}, "doof_at_s": round(d0 / sr, 2), "gain": round(g, 4), "length_s": round(n / sr, 2)}, indent=2) + "\n")
print(out.name, {d.split("-", 3)[-1]: round(p / sr, 2) for d, p in zip(a.sections, pos)}, "length", round(n / sr, 1), "gain", round(g, 3))
