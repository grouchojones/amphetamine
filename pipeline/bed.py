"""Placeholder sound bed: gusting wind, traffic swells in the pauses, house music welling up before B6.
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
ap.add_argument("--wind-db", type=float, default=-35); ap.add_argument("--music-db", type=float, default=-18); ap.add_argument("--traffic-db", type=float, default=-27)
a = ap.parse_args(); SEED, PRE, TAIL = 1998, 5.0, 12.0
out = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"; out.mkdir(exist_ok=False)
man = json.loads((a.run / "manifest.json").read_text()); src = a.run / "soliloquy-dry.wav"
v, sr = sf.read(src); v = np.concatenate([np.zeros(int(PRE * sr)), v]); n = len(v) + int(TAIL * sr); t = np.arange(n) / sr; rng = np.random.default_rng(SEED)
lp = lambda x, f: sosfilt(butter(2, f, fs=sr, output="sos"), x, axis=0)
hp = lambda x, f: sosfilt(butter(2, f, "high", fs=sr, output="sos"), x, axis=0)
rms = lambda x, db: x * 10 ** (db / 20) / np.sqrt((x ** 2).mean())
at = {r_["unit"]: r_["starts_at_s"] + PRE for r_ in man["parts"]}; gap = {r_["unit"]: r_["silence_after_s"] for r_ in man["parts"]}
b6, b7 = at["B6"], at["B7"]

# wind: separate gusts with real lulls between them. Level and brightness rise and fall together.
gust = np.zeros(n); when = -1.0; gusts = []
while when < n / sr:
    rise, fall, size = rng.uniform(1.2, 3), rng.uniform(2, 4.5), rng.uniform(.35, 1)
    d = t - when; gust = np.maximum(gust, size * np.where(d < rise, np.clip(d / rise, 0, 1) ** 2, np.clip(1 - (d - rise) / fall, 0, 1) ** 2))
    gusts.append(round(float(when + rise), 1)); when += rise + fall + rng.uniform(1, 5)
def wind():
    x = rng.standard_normal(n); flutter = 1 + .25 * np.interp(t, np.arange(0, n / sr + 1, .18), rng.uniform(-1, 1, len(np.arange(0, n / sr + 1, .18))))
    low, high = hp(lp(x, 330), 110), hp(lp(x, 900), 250)
    return (low * gust + .7 * high * gust ** 2) * flutter
W = np.stack([wind(), wind()], 1)
W = W / np.sqrt((W[gust > .5] ** 2).mean()) * 10 ** (a.wind_db / 20)  # level is that of the gusts, not the average
W += np.stack([rms(lp(hp(rng.standard_normal(n), 100), 300), -50) for _ in (0, 1)], 1)  # room tone in the lulls
W *= np.clip(t / 1.5, 0, 1)[:, None] * np.clip((n / sr - t) / 4, 0, 1)[:, None]

# traffic: a far-off swell, opening the piece and again in the pauses; each car pans across the window
T = np.zeros((n, 2)); centres = [2.6, at["B2"] - .4, at["B4"] - gap["B3"] / 2, at["B5"] - gap["B4"] / 2, b6 - gap["B5"] + 1.2, n / sr - 6]
for c in centres:
    for k in range(3):
        w, c2 = rng.uniform(1.3, 2.6), c + rng.uniform(-1.2, 1.2); d = (t - c2) / w; e = np.exp(-d ** 2)
        x = hp(lp(rng.standard_normal(n), 700), 70) * e * rng.uniform(.5, 1)
        pan = np.clip(.5 + .4 * d * rng.choice([-1, 1]), .1, .9); T += np.stack([x * np.sqrt(1 - pan), x * np.sqrt(pan)], 1)
ks = np.abs(T).sum(1); T = T / np.sqrt((T[ks > .3 * ks.max()] ** 2).mean()) * 10 ** (a.traffic_db / 20)
T *= np.clip((n / sr - t) / 4, 0, 1)[:, None]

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
# wells up over the B5-B6 gap, stays present under B6 and B7, then comes forward and runs on
env = np.interp(t, [b6 - gap["B5"] - 1.5, b6 - gap["B5"], b6 - .6, b6 + 1, b7 - .5, len(v) / sr, len(v) / sr + 3, len(v) / sr + 9, n / sr],
                [0, .12, 1, .6, .55, .7, 1.5, 1.2, 0])
M *= env[:, None]
mix = W + T + M; mix[:len(v)] += v[:, None]; g = 0.97 / max(.97, np.abs(mix).max()); mix *= g
sf.write(out / "soliloquy-bed.wav", mix, sr, subtype="PCM_16")
(out / "manifest.json").write_text(json.dumps({"run": out.name, "tool": "pipeline/bed.py", "assembly": man["run"],
    "assembly_sha256": hashlib.sha256(src.read_bytes()).hexdigest(), "seed": SEED, "wind_db": a.wind_db, "music_db": a.music_db,
    "tail_s": TAIL, "pre_s": PRE, "traffic_db": a.traffic_db, "traffic_at_s": [round(float(c), 1) for c in centres], "gust_peaks_at_s": gusts, "tool_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "overall_gain_applied": round(float(g), 4), "voice_processing": "none"}, indent=2) + "\n")
r = lambda x: round(float(20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)), 1)
s = lambda a_, b_: slice(int(a_ * sr), int(b_ * sr))
print("gain", round(g, 3), "dur", round(n / sr, 1), "b6", b6, "b7", b7, "gusts", gusts, "traffic", [round(float(c), 1) for c in centres])
print("wind lulls/gusts p10,p90 1s", np.percentile([r(W[s(i, i + 1)]) for i in range(int(n / sr) - 4)], [10, 90]), "traffic open", r(T[s(1, 4)]), "music swell", r(M[s(b6 - 1.5, b6)]), "under B6", r(M[s(b6 + 1, b7 - 1)]), "tail", r(M[s(len(v) / sr + 1, len(v) / sr + 6)]), "voice B6", r(v[s(b6, b6 + 4.5)]))
