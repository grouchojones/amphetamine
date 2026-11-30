"""Placeholder sound bed under an assembled soliloquy: wind throughout, house music welling up before B6.
Everything is synthesised here from a fixed seed. The voice is not processed, only summed.
    python pipeline/bed.py takes/<assembly run> --label mix-a [--wind-db -40] [--music-db -24]
"""
import argparse, datetime, hashlib, json
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser(); ap.add_argument("run", type=Path); ap.add_argument("--label", required=True)
ap.add_argument("--wind-db", type=float, default=-40); ap.add_argument("--music-db", type=float, default=-24)
a = ap.parse_args(); SEED, TAIL = 1998, 7.0
out = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"; out.mkdir(exist_ok=False)
man = json.loads((a.run / "manifest.json").read_text()); src = a.run / "soliloquy-dry.wav"
v, sr = sf.read(src); n = len(v) + int(TAIL * sr); t = np.arange(n) / sr; rng = np.random.default_rng(SEED)
lp = lambda x, f: sosfilt(butter(2, f, fs=sr, output="sos"), x, axis=0)
hp = lambda x, f: sosfilt(butter(2, f, "high", fs=sr, output="sos"), x, axis=0)
rms = lambda x, db: x * 10 ** (db / 20) / np.sqrt((x ** 2).mean())
b6 = next(r["starts_at_s"] for r in man["parts"] if r["unit"] == "B6"); b7 = next(r["starts_at_s"] for r in man["parts"] if r["unit"] == "B7")

# wind: two decorrelated filtered noises with slow gusts
def wind():
    w = hp(lp(rng.standard_normal(n), 520), 110)
    gust = np.interp(t, np.arange(0, n / sr + 5, 2.5), rng.uniform(.25, 1, int(n / sr / 2.5) + 4)[:len(np.arange(0, n / sr + 5, 2.5))])
    return w * gust
W = rms(np.stack([wind(), wind()], 1), a.wind_db) * np.minimum(1, t / 3)[:, None] * np.clip((n / sr - t) / 4, 0, 1)[:, None]

# music: 124 bpm kick, off-beat hat, two-chord minor stabs; then low-passed and reverberated (next room)
beat = 60 / 124; dry = np.zeros(n); kl = np.arange(int(.35 * sr)) / sr
kick = np.sin(2 * np.pi * (48 * kl + 9 * (1 - np.exp(-kl * 28)))) * np.exp(-kl * 9)
hat = hp(rng.standard_normal(int(.06 * sr)), 6000) * np.exp(-np.arange(int(.06 * sr)) / sr * 60) * .25
def add(x, at):
    i = int(at * sr)
    if 0 <= i < n: dry[i:i + len(x)] += x[:n - i]
def stab(fs, d=.3):
    s = np.arange(int(d * sr)) / sr
    return sum(np.sign(np.sin(2 * np.pi * f * s)) for f in fs) * np.exp(-s * 9) * .10
A, F = [110, 164.8, 220, 261.6], [87.3, 130.8, 174.6, 220]
for k in range(int(n / sr / beat)):
    add(kick, k * beat); add(hat, (k + .5) * beat)
    if k % 2: add(stab(A if (k // 8) % 2 == 0 else F), (k + .5) * beat)
ir = rng.standard_normal((int(1.8 * sr), 2)) * np.exp(-np.arange(int(1.8 * sr)) / sr * 3.2)[:, None]
wet = np.stack([fftconvolve(dry, ir[:, c])[:n] for c in (0, 1)], 1)
body = lp(wet, 380) * .75 / np.sqrt((wet ** 2).mean()) + lp(np.stack([dry] * 2, 1), 240) * .35 / np.sqrt((dry ** 2).mean())
M = rms(body, a.music_db)
# nothing before the swell; rises to the start of B6, settles under it, rises again after B7
env = np.interp(t, [b6 - 4.2, b6 - .4, b6 + 1, b7 - .5, len(v) / sr, len(v) / sr + 2.5, len(v) / sr + 5, n / sr],
                [0, 1, .6, .55, .55, 1.3, 1.0, 0])
M *= env[:, None]
mix = W + M; mix[:len(v)] += v[:, None]; g = 0.97 / max(.97, np.abs(mix).max()); mix *= g
sf.write(out / "soliloquy-bed.wav", mix, sr, subtype="PCM_16")
(out / "manifest.json").write_text(json.dumps({"run": out.name, "tool": "pipeline/bed.py", "assembly": man["run"],
    "assembly_sha256": hashlib.sha256(src.read_bytes()).hexdigest(), "seed": SEED, "wind_db": a.wind_db, "music_db": a.music_db,
    "tail_s": TAIL, "overall_gain_applied": round(float(g), 4), "voice_processing": "none"}, indent=2) + "\n")
r = lambda x: round(float(20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)), 1)
s = lambda a_, b_: slice(int(a_ * sr), int(b_ * sr))
print("gain", g, "b6", b6, "b7", b7, "dur", n / sr, "wind", r(W), "music peak window", r(M[s(b6 - .5, b6 + 1)]), "music under B6", r(M[s(b6 + 2, b7 - 1)]), "voice B6", r(v[s(b6, b7 - 1.5)]), "voice B4", r(v[s(28, 30)]))
