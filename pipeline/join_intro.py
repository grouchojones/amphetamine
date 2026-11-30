"""Verse, a cut pause, then title. Dry: trims, 5 ms fades and silence only.
    python pipeline/join_intro.py --verse V.wav --title T.wav --pause 2.0 --label intro-a
"""
import argparse, datetime, hashlib, json
from pathlib import Path
import numpy as np
import soundfile as sf
ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser(); ap.add_argument("--label", required=True); ap.add_argument("--pause", type=float, default=2.0)
ap.add_argument("--verse", required=True); ap.add_argument("--title", required=True); a = ap.parse_args()
out = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"; out.mkdir(exist_ok=False)
sr, parts, rows = 44100, [], []
for k, f, gap in (("verse", a.verse, a.pause), ("title", a.title, 0)):
    x, s = sf.read(ROOT / f); assert s == sr and x.ndim == 1
    n = sr // 100; db = 20 * np.log10(np.sqrt((x[:len(x)//n*n].reshape(-1, n)**2).mean(1)) + 1e-9)
    i = np.where(db > np.percentile(db, 95) - 45)[0]; lo, hi = max(0, i[0] - 2) * n, min(len(x), (i[-1] + 6) * n)
    y = x[lo:hi].copy(); r = np.linspace(0, 1, sr // 200); y[:len(r)] *= r; y[-len(r):] *= r[::-1]
    parts += [y, np.zeros(round(gap * sr))]
    rows.append({"part": k, "file": f, "sha256": hashlib.sha256((ROOT / f).read_bytes()).hexdigest(), "trim_s": [lo / sr, hi / sr], "silence_after_s": gap})
w = np.concatenate(parts); sf.write(out / "intro-dry.wav", w, sr, subtype="PCM_16")
(out / "manifest.json").write_text(json.dumps({"run": out.name, "tool": "pipeline/join_intro.py", "parts": rows}, indent=2) + "\n")
print(f"{len(w)/sr:.1f}s")
