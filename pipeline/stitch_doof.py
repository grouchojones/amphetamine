"""Append scenes 2b and 2c to the running stitch with ONE continuous doof-doof under both.
Each section's own doof (its stem-sfx.wav, which holds only the doof) is taken out of its scene.wav, the sections are joined
with bed overlaps as append.py does, and the beat is laid once from 2b's start, so it runs on through the join without
two beat grids clashing. The 2b part is the same sound as the locked 2b (same seed, level and envelope); it only ends later.
    python pipeline/stitch_doof.py takes/<stitch>/continuous.wav takes/2026-12-02-s2b-mix-c takes/2026-12-02-s2c-mix-c --label stitch-f
"""
import argparse, datetime, hashlib, json
from pathlib import Path
import numpy as np, soundfile as sf
import sfx
ROOT = Path(__file__).resolve().parent.parent; sr = 44100
ap = argparse.ArgumentParser(); ap.add_argument("base"); ap.add_argument("b"); ap.add_argument("c")
ap.add_argument("--overlap-ab", type=float, default=2.0); ap.add_argument("--overlap-bc", type=float, default=2.0); ap.add_argument("--label", required=True); a = ap.parse_args()
J = lambda p: json.loads((ROOT / p / "manifest.json").read_text(encoding="utf-8")); H = lambda p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
A, _ = sf.read(ROOT / a.base)
def nodoof(d):
    m = J(d); assert [s["cue"] for s in m["sfx"]] in (["doof"], ["doof_under"]), "stem-sfx must hold only the doof"
    x, _ = sf.read(ROOT / d / "scene.wav"); s, _ = sf.read(ROOT / d / "stem-sfx.wav"); return x - s, m
B, mb = nodoof(a.b); C, mc = nodoof(a.c)
assert mb["sfx"][0]["cue"] == "doof" and mb["cues"]["cues"][0][3] == -25 and mc["cues"]["cues"][0][3] == -32   # 2b: -25 at full, settles 7 dB; 2c: the settled level
assert abs(mb["final_gain"] - mc["final_gain"]) < 1e-6
pb = len(A) - int(round(a.overlap_ab * sr)); pc = pb + len(B) - int(round(a.overlap_bc * sr)); n = pc + len(C)
y = np.zeros((n, 2)); y[:len(A)] += A; y[pb:pb + len(B)] += B; y[pc:pc + len(C)] += C
d0 = pb + int(mb["sfx"][0]["at_s"] * sr); D = sfx.doof(sr, -25, seconds=(n - d0) / sr) * mb["final_gain"]; y[d0:d0 + len(D)] += D[:n - d0]
pk = float(np.abs(y).max()); g = min(1, .97 / pk); y *= g
out = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"; out.mkdir(exist_ok=False); sf.write(out / "continuous.wav", y, sr, subtype="PCM_16")
ins = [a.base, f"{a.b}/scene.wav", f"{a.b}/stem-sfx.wav", f"{a.c}/scene.wav", f"{a.c}/stem-sfx.wav"]
(out / "manifest.json").write_text(json.dumps({"run": out.name, "tool": "pipeline/stitch_doof.py", "tool_sha256": H("pipeline/stitch_doof.py"), "sfx_sha256": H("pipeline/sfx.py"), "args": vars(a),
    "inputs": {p: H(p) for p in ins}, "b_at_s": round(pb / sr, 2), "c_at_s": round(pc / sr, 2), "doof_at_s": round(d0 / sr, 2), "gain": round(g, 4), "length_s": round(n / sr, 2)}, indent=2) + "\n")
print(out.name, "2b at", round(pb / sr, 2), "2c at", round(pc / sr, 2), "length", round(n / sr, 1), "gain", round(g, 3))
