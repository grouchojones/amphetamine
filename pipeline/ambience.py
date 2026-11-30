"""Steady, voiceless bed for later scenes: wind, distant traffic, far horns, constant low music. No swells.
    python pipeline/ambience.py --seconds 180 --label ambience-a
Fixed seed. The stems share the mix level; scenes cut silence or mute stems in assembly.
"""
import argparse, datetime, hashlib, json
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
from wind import moan
from traffic import cars as car_passes

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--label", required=True)
ap.add_argument("--seconds", type=float, default=180)
ap.add_argument("--wind-db", type=float, default=-35)
ap.add_argument("--music-db", type=float, default=-31)
ap.add_argument("--bass-db", type=float, default=-35)
ap.add_argument("--traffic-db", type=float, default=-31)
ap.add_argument("--horn-db", type=float, default=-40)
a = ap.parse_args()
sr, SEED = 44100, 1998
n = int(a.seconds * sr)
t = np.arange(n) / sr
rng = np.random.default_rng(SEED)
out = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"
out.mkdir(exist_ok=False)
lp = lambda x, f: sosfilt(butter(2, f, fs=sr, output="sos"), x, axis=0)
hp = lambda x, f: sosfilt(butter(2, f, "high", fs=sr, output="sos"), x, axis=0)
rms = lambda x, db: x * 10 ** (db / 20) / np.sqrt((x ** 2).mean())


def loud(x, db):
    e = np.abs(x).sum(1)
    return x * 10 ** (db / 20) / np.sqrt((x[e > .3 * e.max()] ** 2).mean())


# wind: gusts shaped like the accepted mix, with lulls
gust = np.zeros(n); when = -1.0; gusts = []
while when < a.seconds:
    rise, fall, size = rng.uniform(1.2, 3), rng.uniform(2, 4.5), rng.uniform(.35, 1)
    d = t - when
    shape = np.where(d < rise, np.clip(d / rise, 0, 1) ** 2, np.clip(1 - (d - rise) / fall, 0, 1) ** 2)
    gust = np.maximum(gust, size * shape)
    gusts.append(round(float(when + rise), 1))
    when += rise + fall + rng.uniform(1, 5)


def wind():
    x = rng.standard_normal(n)
    k = np.arange(0, a.seconds + 1, .18)
    flutter = 1 + .25 * np.interp(t, k, rng.uniform(-1, 1, len(k)))
    return (hp(lp(x, 330), 110) * gust + .7 * hp(lp(x, 900), 250) * gust ** 2) * flutter


W = np.stack([wind(), wind()], 1)
W = W / np.sqrt((W[gust > .5] ** 2).mean()) * 10 ** (a.wind_db / 20)
W += np.stack([rms(lp(hp(rng.standard_normal(n), 100), 300), -50) for _ in (0, 1)], 1)

# the hissing wind above is superseded; its draws are kept so the layers after it do not change
W, gusts = moan(n, sr, a.wind_db, SEED + 11)

# traffic: swells scattered 12 to 26 s apart, each car panning
T = np.zeros((n, 2)); c = 8.0; cars = []
while c < a.seconds - 4:
    cars.append(round(float(c), 1))
    for _ in range(3):
        w, c2 = rng.uniform(1.3, 2.6), c + rng.uniform(-1.2, 1.2)
        d = (t - c2) / w
        x = hp(lp(rng.standard_normal(n), 700), 70) * np.exp(-d ** 2) * rng.uniform(.5, 1)
        pan = np.clip(.5 + .4 * d * rng.choice([-1, 1]), .1, .9)
        T += np.stack([x * np.sqrt(1 - pan), x * np.sqrt(pan)], 1)
    c += rng.uniform(12, 26)
T = loud(T, a.traffic_db)
# noise swells superseded (they read as surf); draws kept so later layers do not change
T = car_passes(n, sr, cars, a.traffic_db, SEED + 21)

# horns: irregular, roughly one in 40 s, far and reverberant
ir2 = rng.standard_normal((int(2.2 * sr), 2)) * np.exp(-np.arange(int(2.2 * sr)) / sr * 2.6)[:, None]
H = np.zeros((n, 2)); horns = []; c = 14.0
PAIRS = [(370, 466), (311, 392), (392, 494), (330, 415)]
while c < a.seconds - 8:
    d = rng.choice([.16, .3, .6]); f = PAIRS[rng.integers(4)]
    s = np.arange(int(d * sr)) / sr
    y = sum(np.sign(np.sin(2 * np.pi * k * s)) for k in f) * np.minimum(1, s / .03) * np.clip((d - s) / .06, 0, 1)
    e = np.zeros(n); i = int(c * sr); e[i:i + len(y)] = y
    pan = rng.uniform(.15, .85); horns.append(round(float(c), 1))
    wet = np.stack([fftconvolve(lp(e, 1100), ir2[:, k])[:n] for k in (0, 1)], 1)
    H += wet * np.array([1 - pan, pan]) * 2
    c += rng.uniform(26, 52)
H = loud(H, a.horn_db)

# music and bass: constant, the accepted mix's backing without the top line
beat = 60 / 124
dry, bs = np.zeros(n), np.zeros(n)
kl = np.arange(int(.35 * sr)) / sr
kick = np.sin(2 * np.pi * (48 * kl + 9 * (1 - np.exp(-kl * 28)))) * np.exp(-kl * 9)
A, F = [110, 164.8, 220, 261.6], [87.3, 130.8, 174.6, 220]


def add(z, x, at):
    i = int(at * sr)
    if i < n:
        z[i:i + len(x)] += x[:n - i]


def stab(fs):
    s = np.arange(int(.3 * sr)) / sr
    return sum(np.sign(np.sin(2 * np.pi * f * s)) for f in fs) * np.exp(-s * 9) * .10


for k in range(int(a.seconds / beat)):
    minor = (k // 8) % 2 == 0
    add(dry, kick, k * beat)
    if k % 2:
        add(dry, stab(A if minor else F), (k + .5) * beat)
    for off, d, vol in ((.5, .42, 1), (.75, .2, .55)):
        s = np.arange(int(d * beat * sr)) / sr
        f = 55.0 if minor else 43.65
        y = np.sin(2 * np.pi * f * s) + .5 * np.sin(4 * np.pi * f * s)
        add(bs, vol * y * np.minimum(1, s / .008) * np.clip((len(s) / sr - s) / .03, 0, 1), (k + off) * beat)
ir = rng.standard_normal((int(1.8 * sr), 2)) * np.exp(-np.arange(int(1.8 * sr)) / sr * 3.2)[:, None]
wet = np.stack([fftconvolve(dry, ir[:, k])[:n] for k in (0, 1)], 1)
body = lp(wet, 380) * .75 / np.sqrt((wet ** 2).mean()) + lp(np.stack([dry] * 2, 1), 240) * .35 / np.sqrt((dry ** 2).mean())
M = rms(body, a.music_db)
B = rms(np.stack([lp(bs, 260)] * 2, 1), a.bass_db)

fade = (np.minimum(1, t / 2) * np.clip((a.seconds - t) / 4, 0, 1))[:, None]
stems = {"wind": W, "traffic": T, "horns": H, "music": M, "bass": B}
mix = sum(stems.values()) * fade
g = min(1.0, .97 / np.abs(mix).max())
sf.write(out / "ambience.wav", mix * g, sr, subtype="PCM_16")
for k, x in stems.items():
    sf.write(out / f"stem-{k}.wav", x * fade * g, sr, subtype="PCM_16")
(out / "manifest.json").write_text(json.dumps({
    "run": out.name, "tool": "pipeline/ambience.py",
    "tool_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    "args": vars(a), "seed": SEED, "gust_peaks_s": gusts, "traffic_s": cars,
    "horns_s": horns, "gain": round(float(g), 4)}, indent=2) + "\n")
lv = lambda x: round(float(20 * np.log10(np.sqrt((x ** 2).mean()))), 1)
print("horns", horns, "cars", cars, "peak", round(float(np.abs(mix).max() * g), 2), {k: lv(x) for k, x in stems.items()})
print("level per 30 s", [lv(mix[i * 30 * sr:(i + 1) * 30 * sr]) for i in range(int(a.seconds // 30))])
