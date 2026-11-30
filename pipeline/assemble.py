"""Cut the soliloquy from casting/selections.json. Dry: trims, 5 ms fades and silence; no gain, EQ or stretch.
    python pipeline/assemble.py --label rough-a
"""
import argparse, datetime, hashlib, json
from pathlib import Path
import numpy as np
import soundfile as sf
ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser(); ap.add_argument("--label", required=True); ap.add_argument("--b5", help="override the B5 take"); a = ap.parse_args()
raw = (ROOT / "casting" / "selections.json").read_bytes(); S = json.loads(raw)
if a.b5: S["B5"] = {"file": a.b5, "status": "override"}
out = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"; out.mkdir(exist_ok=False)
sr, parts, rows, t = 44100, [], [], 0.0
for u in [f"B{i}" for i in range(1, 8)]:
    p = ROOT / S[u]["file"]; x, s = sf.read(p); assert s == sr and x.ndim == 1
    n = sr // 100; db = 20 * np.log10(np.sqrt((x[:len(x)//n*n].reshape(-1, n)**2).mean(1)) + 1e-9)
    k = np.where(db > np.percentile(db, 95) - 45)[0]
    lo, hi = max(0, k[0] - 2) * n, min(len(x), (k[-1] + 6) * n); y = x[lo:hi].copy()
    r = np.linspace(0, 1, sr // 200); y[:len(r)] *= r; y[-len(r):] *= r[::-1]
    g = S["silence_after_s"].get(u, 0); parts += [y, np.zeros(round(g * sr))]
    rows.append({"unit": u, **S[u], "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                 "trim_s": [round(lo/sr, 3), round(hi/sr, 3)], "starts_at_s": round(t, 2), "silence_after_s": g})
    t += len(y) / sr + g
sf.write(out / "soliloquy-dry.wav", np.concatenate(parts), sr, subtype="PCM_16")
(out / "manifest.json").write_text(json.dumps({"run": out.name, "tool": "pipeline/assemble.py",
    "selections_sha256": hashlib.sha256(raw).hexdigest(), "parts": rows}, indent=2) + "\n")
print(f"{t:.1f}s", [(r["unit"], r["starts_at_s"]) for r in rows])
