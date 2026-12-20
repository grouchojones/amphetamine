"""Assemble a two-voice scene over the steady bed. Ghost: dry, centred, unprocessed. Woman: in the room (pan, level, distance, short room tail).
    python pipeline/scene.py direction/scene1.json casting/scene1-takes.json --ambience takes/<ambience> --label scene1-a
"""
import argparse, datetime, hashlib, json, subprocess
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser(); ap.add_argument("units"); ap.add_argument("takes"); ap.add_argument("--ambience", required=True); ap.add_argument("--label", required=True)
ap.add_argument("--lead", type=float, default=7.0); ap.add_argument("--room-db", type=float, default=-4.0, help="Woman, relative to full"); ap.add_argument("--woman-tempo", type=float, default=1.0, help="Woman only, pitch kept (ffmpeg atempo); 10 percent at most"); ap.add_argument("--ghost-tempo", type=float, default=1.0, help="Ghost, pitch kept; at most 10 percent"); ap.add_argument("--tempo-unit", action="append", default=[], help="UNIT=FACTOR overrides the voice tempo"); ap.add_argument("--ghost-db", type=float, default=0.0, help="Ghost, relative to full; gain only, no processing"); ap.add_argument("--ghost-level", type=float, help="set every Ghost line to this active RMS (dBFS, before --gain); gain only; replaces --ghost-db"); ap.add_argument("--ghost-level-unit", action="append", default=[], help="UNIT=dBFS overrides --ghost-level"); ap.add_argument("--gain", type=float, default=.79)
ap.add_argument("--bed-offset", type=float, default=60.0); ap.add_argument("--tail", type=float, default=6.0); ap.add_argument("--line-stems", action="store_true", help="also write each placed line, final gain applied, to lines/ (render pass audit)")
a = ap.parse_args(); sr = 44100
U = json.loads((ROOT / a.units).read_text(encoding="utf-8")); T = json.loads((ROOT / a.takes).read_text(encoding="utf-8"))
out = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"; out.mkdir(exist_ok=False)
def trim(p):
    x, s = sf.read(ROOT / p); assert s == sr and x.ndim == 1
    n = sr // 100; db = 20 * np.log10(np.sqrt((x[:len(x)//n*n].reshape(-1, n)**2).mean(1)) + 1e-9)
    k = np.where(db > np.percentile(db, 95) - 45)[0]; y = x[max(0, k[0] - 2) * n:min(len(x), (k[-1] + 6) * n)].copy()
    r = np.linspace(0, 1, sr // 200); y[:len(r)] *= r; y[-len(r):] *= r[::-1]; return y
assert all(.9 <= q <= 1.1 for q in (a.woman_tempo, a.ghost_tempo))
OVER = {k: float(q) for k, q in (z.split("=") for z in a.tempo_unit)}; assert all(.9 <= q <= 1.1 for q in OVER.values())
def tempo(y, f):
    if f == 1: return y
    q = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-af", f"atempo={f}", "-f", "f32le", "-"], input=y.astype("<f4").tobytes(), capture_output=True, check=True)
    return np.frombuffer(q.stdout, "<f4").astype(float)
rng = np.random.default_rng(1998); L = int(.55 * sr); ir = rng.standard_normal((L, 2)) * np.exp(-np.arange(L) / sr * 9)[:, None]
for d, g in ((.011, .5), (.019, .4), (.031, .3), (.047, .2)): ir[int(d * sr), 0] += g * 8; ir[int((d + .004) * sr), 1] += g * 8
ir = sosfilt(butter(2, 5200, fs=sr, output="sos"), ir, axis=0); ir *= .16 / np.sqrt((ir ** 2).sum(0))
def room(y):  # a step back: less top, less close bass, left of centre, a short room around it
    y = sosfilt(butter(1, 7500, fs=sr, output="sos"), sosfilt(butter(1, 110, "high", fs=sr, output="sos"), y))
    d = np.stack([y * .92, y * .62], 1); w = np.stack([fftconvolve(y, ir[:, c])[:len(y) + L] for c in (0, 1)], 1)
    z = np.zeros((len(y) + L, 2)); z[:len(y)] += d; z[:len(w)] += w * 1.6; return z * 10 ** (a.room_db / 20)
LEV = {k: float(q) for k, q in (z.split("=") for z in a.ghost_level_unit)}
def ghost_gain(y, u):
    lev = LEV.get(u, a.ghost_level)
    if lev is None: return 10 ** (a.ghost_db / 20)
    e = np.sqrt((y[:len(y) // 441 * 441].reshape(-1, 441) ** 2).mean(1)); e = e[e > .2 * np.percentile(e, 95)]
    return 10 ** (lev / 20) / np.sqrt((e ** 2).mean())
parts, t, rows = [], a.lead, []
for i, (u, v) in enumerate((k, v) for k, v in U.items() if k[0] != "_"):
    y = trim(T["takes"][u]); y = y if "cue" in v else tempo(y, OVER.get(u, a.woman_tempo if v["voice"] == "W" else a.ghost_tempo)); z = room(y) if v["voice"] == "W" else np.stack([y, y], 1) * ghost_gain(y, u)
    parts.append((t, z)); rows.append({"unit": u, "voice": v["voice"], "file": T["takes"][u], "sha256": hashlib.sha256((ROOT / T["takes"][u]).read_bytes()).hexdigest(), "starts_at_s": round(t, 2)})
    t += len(y) / sr + T["silence_after_s"].get(u, .7)
n = int((t + a.tail) * sr); mix = np.zeros((n, 2))
for s, z in parts: i = int(s * sr); m = min(len(z), n - i); mix[i:i + m] += z[:m]
o = int(a.bed_offset * sr); st = {k: sf.read(ROOT / a.ambience / f"stem-{k}.wav")[0][o:o + n] for k in ("wind", "traffic", "horns", "music", "bass")}
assert all(len(x) == n for x in st.values()), "ambience too short"
tt = np.arange(n) / sr
# the unseen door: music swells as she comes in, cuts with the door, then the low pulse below
door = np.interp(tt, [0, 2.2, 4.6, 5.2, 5.6, a.lead], [1, 1, 5.5, 5.5, 1, 1])
hp = sosfilt(butter(1, 60, "high", fs=sr, output="sos"), st["music"], axis=0)
st["music"] = hp * door[:, None]; st["bass"] = st["bass"] * np.minimum(door, 2.0)[:, None]
bed = sum(st.values()) * np.clip((n / sr - tt) / 3, 0, 1)[:, None]
mix = (mix + bed) * a.gain; pk = np.abs(mix).max(); g = min(1, .97 / pk); mix *= g
if a.line_stems:   # each line as it sits in scene.wav (same gains, pre-PCM)
    (out / "lines").mkdir()
    for j, (s_, z) in enumerate(parts): np.save(out / "lines" / f"{j:02d}-{rows[j]['voice']}.npy", (z * a.gain * g).astype(np.float32)); rows[j]["sample"] = int(s_ * sr)
sf.write(out / "scene.wav", mix, sr, subtype="PCM_16"); sf.write(out / "stem-bed.wav", bed * a.gain * g, sr, subtype="PCM_16")
(out / "manifest.json").write_text(json.dumps({"run": out.name, "tool": "pipeline/scene.py", "tool_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "args": {k: v for k, v in vars(a).items() if k != "line_stems"}, "silence_after_s": T["silence_after_s"], "parts": rows, "final_gain": round(float(a.gain * g), 4)}, indent=2) + "\n")
print("length", round(n / sr, 1), "gain", round(g, 3), [(r["unit"], r["starts_at_s"]) for r in rows])
