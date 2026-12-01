"""Replace turns of an exchange take with separately generated lines, keeping everything else sample for sample.
    python pipeline/splice_exchange.py --take T.wav --sub 2.8-3.84=A.wav ... --match 9.68-19.04 --offset-db -2 --label L
Each span is widened to the quietest point of the pause either side; pauses before and after the new line are kept. Gain only on the new lines.
"""
import argparse, datetime, hashlib, json
from pathlib import Path
import numpy as np, soundfile as sf
ROOT = Path(__file__).resolve().parent.parent; sr = 44100
ap = argparse.ArgumentParser(); ap.add_argument("--take", required=True); ap.add_argument("--sub", nargs="+", required=True); ap.add_argument("--match", required=True); ap.add_argument("--offset-db", type=float, default=-2.0); ap.add_argument("--label", required=True); a = ap.parse_args()
H = lambda p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
def rd(p):
    x, s = sf.read(ROOT / p); assert s == sr; return x if x.ndim == 1 else x.mean(1)
def act(y):
    e = np.sqrt((y[:len(y) // 441 * 441].reshape(-1, 441) ** 2).mean(1)); e = e[e > .2 * np.percentile(e, 95)]; return np.sqrt((e ** 2).mean())
def edges(y, db=38):
    e = 20 * np.log10(np.sqrt((y[:len(y) // 441 * 441].reshape(-1, 441) ** 2).mean(1)) + 1e-9); k = np.where(e > np.percentile(e, 95) - db)[0]; return k[0] * 441, (k[-1] + 1) * 441
x = rd(a.take); m0, m1 = (float(v) for v in a.match.split("-")); target = act(x[int(m0 * sr):int(m1 * sr)]) * 10 ** (a.offset_db / 20)
def quiet(c, lo, hi):  # quietest 10 ms near c
    i = np.arange(int(max(0, c - lo) * sr), int(min(len(x) / sr, c + hi) * sr) - 441, 220); return int(i[np.argmin([(x[k:k+441] ** 2).mean() for k in i])] + 220)
fade = lambda y, up=True: y * (np.r_[np.linspace(0, 1, 220), np.ones(len(y) - 220)] if up else np.r_[np.ones(len(y) - 220), np.linspace(1, 0, 220)])
parts, rows, cur, pos = [], [], 0, 0
for s in a.sub:
    span, f = s.split("=", 1); p, q = (float(v) for v in span.split("-"))
    i, j = quiet(p, .4, .12), quiet(q, .12, .45); seg = x[i:j]; lo, hi = edges(seg)   # where the old line actually sits inside its slot
    n = rd(f); u, w = edges(n, 45); n = n[max(0, u - 441):min(len(n), w + 2205)].copy(); g = target / act(n); n = fade(fade(n), False) * g
    keep = fade(fade(x[cur:i].copy(), cur == 0 and False or True) if cur else x[cur:i].copy(), False)
    pre, post = np.zeros(lo), np.zeros(max(0, len(seg) - hi)); parts += [keep, pre, n, post]; pos += len(keep) + len(pre)
    rows.append({"replaced_s": [round(i / sr, 3), round(j / sr, 3)], "file": f, "sha256": H(f), "gain_db": round(float(20 * np.log10(g)), 1), "new_line_at_s": round(pos / sr, 3), "new_line_len_s": round(len(n) / sr, 3)}); pos += len(n) + len(post); cur = j
parts.append(fade(x[cur:].copy())); y = np.concatenate(parts); assert np.abs(y).max() <= 1
out = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"; out.mkdir(exist_ok=False); sf.write(out / "exchange.wav", y, sr, subtype="PCM_16")
(out / "manifest.json").write_text(json.dumps({"run": out.name, "tool": "pipeline/splice_exchange.py", "tool_sha256": H("pipeline/splice_exchange.py"), "args": vars(a), "take_sha256": H(a.take), "subs": rows}, indent=2) + "\n"); print(len(y) / sr, *rows, sep="\n")
