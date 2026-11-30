"""The party door: open (music and crowd burst in), shut (slam, and the hubbub dies). Synthesised from its own seed.
Crowd = babble layered from the design previews of voices that were NOT cast, so it is people, not noise.
Music = the bed's 124 bpm Am/F house, full range as if the door were open, phase-locked to the bed by absolute time.
"""
import glob
import numpy as np
import soundfile as sf
from pathlib import Path
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly

ROOT = Path(__file__).resolve().parent.parent
CROWD = ["takes/2026-11-30-woman-design-a/W1-even-dial.wav", "takes/2026-11-30-woman-design-a/W3-husky.wav",
         "takes/2026-11-30-woman-design-a/W4-bright-sharp.wav", "takes/2026-11-30-man-design-a/M1-geezer.wav",
         "takes/2026-11-30-man-design-a/M2-gravel.wav", "takes/2026-11-30-man-design-a/M4-soulful.wav"]
BEAT = 60 / 124
rmsn = lambda x, db: x * 10 ** (db / 20) / np.sqrt((x ** 2).mean())


def hall(sr, rng, sec, decay, top):
    L = int(sec * sr)
    ir = rng.standard_normal((L, 2)) * np.exp(-np.arange(L) / sr * decay)[:, None]
    return sosfilt(butter(2, top, fs=sr, output="sos"), ir, axis=0)


def wet(x, ir):
    return np.stack([fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in (0, 1)], 1)


def music(n, sr, t0, rng):
    """t0 = bed time at sample 0"""
    z = np.zeros(n); t = t0 + np.arange(n) / sr
    k0 = int(np.floor(t0 / BEAT)) - 1
    for k in range(k0, int((t0 + n / sr) / BEAT) + 1):
        def put(y, at):
            i = int((at - t0) * sr); a, b = max(0, -i), min(len(y), n - i)
            if b > a: z[i + a:i + b] += y[a:b]
        s = np.arange(int(.35 * sr)) / sr
        put(1.3 * np.sin(2 * np.pi * (48 * s + 9 * (1 - np.exp(-s * 28)))) * np.exp(-s * 9), k * BEAT)
        h = np.arange(int(.09 * sr)) / sr
        put(.16 * sosfilt(butter(2, 7000, "high", fs=sr, output="sos"), rng.standard_normal(len(h))) * np.exp(-h * 45), (k + .5) * BEAT)
        if k % 2:
            c = np.arange(int(.16 * sr)) / sr
            put(.35 * sosfilt(butter(2, (900, 5000), "band", fs=sr, output="sos"), rng.standard_normal(len(c))) * np.exp(-c * 26), k * BEAT)
            fs = [110, 164.8, 220, 261.6, 440, 523.2] if (k // 8) % 2 == 0 else [87.3, 130.8, 174.6, 220, 349.2, 440]
            q = np.arange(int(.4 * sr)) / sr
            put(.06 * sum(np.sign(np.sin(2 * np.pi * f * q)) for f in fs) * np.exp(-q * 7), (k + .5) * BEAT)
        b = np.arange(int(.42 * BEAT * sr)) / sr; f = 55.0 if (k // 8) % 2 == 0 else 43.65
        put(.5 * (np.sin(2 * np.pi * f * b) + .6 * np.sin(4 * np.pi * f * b)) * np.clip((len(b) / sr - b) / .03, 0, 1), (k + .5) * BEAT)
    x = np.stack([z, z], 1)
    return x * .8 + wet(x, hall(sr, rng, 1.2, 5, 6000)) * .05


def crowd(n, sr, rng, voices=34):
    src = []
    for p in CROWD:
        x, s = sf.read(ROOT / p); x = x.mean(1) if x.ndim > 1 else x
        src.append(x / np.sqrt((x ** 2).mean()))
    out = np.zeros((n, 2))
    for v in range(voices):
        x = src[v % len(src)]
        x = resample_poly(x, 100, int(rng.integers(86, 118)))   # different people from six voices
        y = np.tile(np.roll(x, int(rng.integers(len(x)))), int(np.ceil(n / len(x))))[:n]
        g, p = rng.uniform(.3, 1), rng.uniform(.1, .9)
        out += np.stack([y * np.sqrt(1 - p), y * np.sqrt(p)], 1) * g
    out = sosfilt(butter(2, 160, "high", fs=sr, output="sos"), out, axis=0)
    return out * .5 + wet(out, hall(sr, rng, 1.4, 5, 4500)) * .05


def slam(sr, rng, sec=1.6):
    n = int(sec * sr); t = np.arange(n) / sr
    thud = np.sin(2 * np.pi * (62 * t + 4 * (1 - np.exp(-t * 40)))) * np.exp(-t * 13)
    wood = sosfilt(butter(2, (140, 900), "band", fs=sr, output="sos"), rng.standard_normal(n)) * np.exp(-t * 38) * 2.4
    latch = np.zeros(n); i = int(.028 * sr)
    latch[i:] = sosfilt(butter(2, (1800, 5200), "band", fs=sr, output="sos"), rng.standard_normal(n - i)) * np.exp(-np.arange(n - i) / sr * 160) * .9
    x = np.stack([thud + wood + latch] * 2, 1)
    x = x + wet(x, hall(sr, rng, .7, 9, 3500)) * .05
    return x / np.abs(x).max() * np.clip((sec - t) / .3, 0, 1)[:, None]


def entrance(n, sr, t_open, t_slam, t0, music_db=-15, crowd_db=-17, slam_peak=1.1, seed=2024):
    """Stereo stem of n samples: burst in at t_open, gone at t_slam. t0 = bed time at sample 0."""
    rng = np.random.default_rng(seed); t = np.arange(n) / sr
    m, c = rmsn(music(n, sr, t0, rng), music_db), rmsn(crowd(n, sr, rng), crowd_db)
    env = np.clip((t - t_open) / .22, 0, 1) ** 1.5 * np.clip((t_slam + .02 - t) / .05, 0, 1)   # open fast, cut by the door
    out = (m + c) * env[:, None]
    s = slam(sr, rng) * slam_peak; i = int(t_slam * sr); k = min(len(s), n - i); out[i:i + k] += s[:k]
    return out
