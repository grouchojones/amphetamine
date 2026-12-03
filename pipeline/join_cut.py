"""Edit one take by keeping spans and joining them with equal-power crossfades: for closing a gap inside a word,
or taking a held vowel shorter. Writes takes/<date>-<label>/<name>.wav and a manifest with the source, spans and fade.
    python pipeline/join_cut.py takes/2026-12-03-s2e-man-strange-wail/MSTR-t06.wav --keep 0:2.30 3.46:end --fade 0.08 --label s2e-man-strange-edit
"""
import argparse, datetime, hashlib, json
from pathlib import Path
import numpy as np, soundfile as sf
ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("--keep", nargs="+", required=True, help="spans in seconds, a:b, 'end' allowed")
ap.add_argument("--fade", type=float, default=.08); ap.add_argument("--label", required=True); ap.add_argument("--name", default=None); a = ap.parse_args()
x, sr = sf.read(ROOT / a.src); k = int(a.fade * sr); spans = []
for s in a.keep:
    p, q = s.split(":"); spans.append((float(p), len(x) / sr if q == "end" else float(q)))
# each join overlaps the fade: the end of one piece runs k samples past its cut, the next starts k samples before its own
pieces = [x[max(0, int(p * sr) - (k // 2 if i else 0)):min(len(x), int(q * sr) + (k - k // 2 if i < len(spans) - 1 else 0))] for i, (p, q) in enumerate(spans)]
t = np.linspace(0, np.pi / 2, k); fo, fi = np.cos(t), np.sin(t)
if x.ndim > 1: fo, fi = fo[:, None], fi[:, None]
y = pieces[0]
for z in pieces[1:]:
    y = np.concatenate([y[:-k], y[-k:] * fo + z[:k] * fi, z[k:]])
out = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"; out.mkdir(exist_ok=True)
name = a.name or Path(a.src).stem + "-joined"; sf.write(out / f"{name}.wav", y, sr, subtype="PCM_16")
H = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
man = out / "manifest.json"; M = json.loads(man.read_text(encoding="utf-8")) if man.exists() else {"run": out.name, "tool": "pipeline/join_cut.py", "edits": []}
M["tool_sha256"] = H(ROOT / "pipeline/join_cut.py"); M["edits"].append({"file": f"{name}.wav", "source": a.src, "source_sha256": H(ROOT / a.src), "keep_s": spans, "fade_s": a.fade, "length_s": round(len(y) / sr, 3)})
man.write_text(json.dumps(M, indent=2) + "\n", encoding="utf-8"); print(out.name, name, round(len(y) / sr, 2), "s")
