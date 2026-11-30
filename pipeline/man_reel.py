"""The Man's audition reel: entrance through the party door, then the recitation and the last line, over the steady bed.
    python pipeline/man_reel.py casting/man-reel-a.json --label man-reel-a
Cues: [file, rms dBFS, silence after s]; "open"/"slam" mark the door. Man: in the room, right of centre. Gain, pan, room only.
"""
import argparse, datetime, hashlib, json
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
import door
ROOT = door.ROOT; sr = 44100
ap = argparse.ArgumentParser(); ap.add_argument("cues", type=Path); ap.add_argument("--label", required=True); ap.add_argument("--bed-offset", type=float, default=60.0); a = ap.parse_args()
C = json.loads(a.cues.read_text(encoding="utf-8")); out = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"; out.mkdir(exist_ok=False)
rng = np.random.default_rng(1999); L = int(.55 * sr); ir = rng.standard_normal((L, 2)) * np.exp(-np.arange(L) / sr * 9)[:, None]
ir = sosfilt(butter(2, 5200, fs=sr, output="sos"), ir, axis=0); ir *= .16 / np.sqrt((ir ** 2).sum(0))
def trim(p):
    x, s = sf.read(ROOT / p); assert s == sr and x.ndim == 1
    n = sr // 100; db = 20 * np.log10(np.sqrt((x[:len(x)//n*n].reshape(-1, n)**2).mean(1)) + 1e-9)
    k = np.where(db > np.percentile(db, 95) - 45)[0]; return x[max(0, k[0] - 2) * n:min(len(x), (k[-1] + 6) * n)].copy()
def lev(y, db):
    e = np.sqrt((y[:len(y) // 441 * 441].reshape(-1, 441) ** 2).mean(1)); e = e[e > .2 * np.percentile(e, 95)]; return y * 10 ** (db / 20) / np.sqrt((e ** 2).mean())
t, parts, rows, mark = 0.0, [], [], {}
for c in C["cues"]:
    if c[0] in ("open", "slam"): mark[c[0]] = t; t += c[1]; continue
    if c[0] == "wait": t += c[1]; continue
    y = lev(trim(c[0]), c[1]); z = np.zeros((len(y) + L - 1, 2)); z[:len(y)] += np.stack([y * .62, y * .92], 1)
    z += np.stack([fftconvolve(y, ir[:, k])[:len(y) + L] for k in (0, 1)], 1) * 1.6
    parts.append((t, z)); rows.append({"file": c[0], "sha256": hashlib.sha256((ROOT / c[0]).read_bytes()).hexdigest(), "starts_at_s": round(t, 2), "rms_db": c[1]}); t += len(y) / sr + c[2]
n = int((t + 4) * sr); mix = np.zeros((n, 2))
for s, z in parts: i = int(s * sr); m = min(len(z), n - i); mix[i:i + m] += z[:m]
o = int(a.bed_offset * sr); bed = sum(sf.read(ROOT / C["ambience"] / f"stem-{k}.wav")[0][o:o + n] for k in ("wind", "traffic", "horns", "music", "bass")); assert len(bed) == n, "ambience too short"
mix += bed * np.clip((n / sr - np.arange(n) / sr) / 3, 0, 1)[:, None]
d = door.entrance(n, sr, mark["open"], mark["slam"], a.bed_offset); mix += d
mix *= .79; g = min(1, .97 / np.abs(mix).max()); mix *= g
sf.write(out / "reel.wav", mix, sr, subtype="PCM_16"); sf.write(out / "stem-door.wav", np.clip(d * .79 * g, -1, 1), sr, subtype="PCM_16")
H = lambda f: hashlib.sha256((ROOT / "pipeline" / f).read_bytes()).hexdigest()
(out / "manifest.json").write_text(json.dumps({"run": out.name, "tool": "pipeline/man_reel.py", "tool_sha256": H("man_reel.py"), "door_sha256": H("door.py"), "args": {"cues": str(a.cues), "label": a.label, "bed_offset": a.bed_offset}, "ambience": C["ambience"], "door_s": mark, "crowd_sources": door.CROWD, "parts": rows, "final_gain": round(float(.79 * g), 4)}, indent=2) + "\n", encoding="utf-8")
print("length", round(n / sr, 1), "gain", round(float(g), 3), {k: round(v, 2) for k, v in mark.items()}, [(Path(r["file"]).stem, r["starts_at_s"]) for r in rows])
