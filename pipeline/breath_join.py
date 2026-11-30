"""Join one breath to the head of one take, dry. Writes a takes/ run with manifest.
    python pipeline/breath_join.py --take T.wav --breath B.wav [B2.wav ...] --label L [--gap 0.18]
No gain or processing on either side, except 10 ms fades at the breath's cut points.
"""
import argparse, datetime, hashlib, json
from pathlib import Path
import numpy as np
import soundfile as sf
ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--take", type=Path, required=True)
ap.add_argument("--breath", type=Path, nargs="+", required=True)
ap.add_argument("--label", required=True); ap.add_argument("--gap", type=float, default=.18)
a = ap.parse_args()
out = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"; out.mkdir(exist_ok=False)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
T, sr = sf.read(a.take); rows = []
for i, p in enumerate(a.breath, 1):
    x, s = sf.read(p); assert s == sr
    n = sr // 50; db = 20 * np.log10(np.sqrt((x[:len(x)//n*n].reshape(-1, n)**2).mean(1)) + 1e-9)
    k = np.where(db > db.max() - 30)[0]; lo, hi = k[0] * n, min((k[-1] + 1) * n, len(x))
    b = x[lo:hi].copy(); r = np.linspace(0, 1, sr // 100); b[:len(r)] *= r; b[-len(r):] *= r[::-1]
    name = f"join-{i:02d}.wav"
    sf.write(out / name, np.concatenate([b, np.zeros(round(a.gap * sr)), T]), sr, subtype="PCM_16")
    rows.append({"file": name, "breath": p.as_posix(), "breath_sha256": sha(p), "cut_s": [lo/sr, hi/sr],
                 "breath_peak_dbfs": round(float(db.max()), 1), "take": a.take.as_posix(),
                 "take_sha256": sha(a.take), "gap_s": a.gap, "gain_db": 0, "sha256": sha(out / name)})
(out / "manifest.json").write_text(json.dumps({"run": out.name, "tool": "pipeline/breath_join.py", "joins": rows}, indent=2) + "\n")
for r in rows: print(r["file"], r["cut_s"], r["breath_peak_dbfs"])
