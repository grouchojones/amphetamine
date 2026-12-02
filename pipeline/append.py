"""Append a section to the running stitch, overlapping where both beds are the same bed (linear fades sum to one).
    python pipeline/append.py takes/<stitch>/continuous.wav takes/<section>/scene.wav --overlap 2.0 --label stitch-c
"""
import argparse, datetime, hashlib, json
from pathlib import Path
import numpy as np, soundfile as sf
ROOT = Path(__file__).resolve().parent.parent; sr = 44100
ap = argparse.ArgumentParser(); ap.add_argument("base"); ap.add_argument("add"); ap.add_argument("--overlap", type=float, required=True); ap.add_argument("--label", required=True); a = ap.parse_args()
A, _ = sf.read(ROOT / a.base); B, _ = sf.read(ROOT / a.add); k = int(round(a.overlap * sr))
y = np.zeros((len(A) + len(B) - k, 2)); y[:len(A)] += A; y[len(A) - k:] += B; assert np.abs(y).max() <= 1
out = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"; out.mkdir(exist_ok=False); sf.write(out / "continuous.wav", y, sr, subtype="PCM_16")
H = lambda p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
(out / "manifest.json").write_text(json.dumps({"run": out.name, "tool": "pipeline/append.py", "tool_sha256": H("pipeline/append.py"), "args": vars(a), "inputs": {a.base: H(a.base), a.add: H(a.add)}, "added_at_s": round((len(A) - k) / sr, 2), "length_s": round(len(y) / sr, 2)}, indent=2) + "\n")
print(out.name, "added at", round((len(A) - k) / sr, 2), "length", round(len(y) / sr, 1), "peak", round(float(np.abs(y).max()), 3))
