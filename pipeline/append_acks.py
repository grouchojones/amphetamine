"""Append the acknowledgements to the stitched play: the acks open on the night wind where the play's coda leaves it, so the
two overlap for --overlap s, the play's last wind fading out under the acks' wind fading in (equal power: two stretches
of the same wind stem, uncorrelated).

    python pipeline/append_acks.py takes/2026-12-05-stitch-q/continuous.wav takes/2026-12-05-acks-c/acks.wav --label stitch-r
"""
import argparse, datetime, hashlib, json
from pathlib import Path
import numpy as np, soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser(); ap.add_argument("play"); ap.add_argument("acks"); ap.add_argument("--overlap", type=float, default=2.0)
ap.add_argument("--label", required=True); a = ap.parse_args()
x, sr = sf.read(ROOT / a.play); y, s2 = sf.read(ROOT / a.acks); assert sr == s2 and x.ndim == y.ndim == 2
L = int(a.overlap * sr); th = np.linspace(0, np.pi / 2, L)[:, None]
mid = x[-L:] * np.cos(th) + y[:L] * np.sin(th)
out = np.concatenate([x[:-L], mid, y[L:]]); g = min(1.0, .97 / np.abs(out).max()); out *= g
d = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"; d.mkdir(exist_ok=False)
sf.write(d / "continuous.wav", out, sr, subtype="PCM_16")
H = lambda p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
(d / "manifest.json").write_text(json.dumps({"run": d.name, "tool": "pipeline/append_acks.py", "tool_sha256": H("pipeline/append_acks.py"),
    "args": vars(a), "inputs": {a.play: H(a.play), a.acks: H(a.acks)}, "acks_start_s": round((len(x) - L) / sr, 2), "gain": g,
    "length_s": round(len(out) / sr, 2)}, indent=2) + "\n", encoding="utf-8")
print(d.name, "acks from", round((len(x) - L) / sr, 1), "length", round(len(out) / sr, 1), "gain", round(g, 3))
