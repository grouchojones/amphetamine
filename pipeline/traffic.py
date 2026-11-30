"""Distant traffic without noise swells, which read as surf. A steady low city hum (it drifts, it never breaks
like a wave), and cars as engine tones: harmonics that drop in pitch as they pass, panning across the window.
Own random source, so no other layer moves.
"""
import numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt


def cars(n, sr, centres, db, seed, hum_db=-46):
    rng = np.random.default_rng(seed)
    t = np.arange(n) / sr
    out = np.zeros((n, 2))
    for c in centres:
        for _ in range(int(rng.integers(1, 3))):  # one or two cars, not three overlapping washes
            c2, w = c + rng.uniform(-1.5, 1.5), rng.uniform(1.4, 2.6)
            lo, hi = max(0, int((c2 - 4 * w) * sr)), min(n, int((c2 + 4 * w) * sr))
            if hi <= lo:
                continue
            d = (t[lo:hi] - c2) / w
            f0 = rng.uniform(62, 105)
            f = f0 * (1 - .07 * np.tanh(1.6 * d)) * (1 + .006 * np.sin(2 * np.pi * rng.uniform(.4, .9) * t[lo:hi]))
            ph = 2 * np.pi * np.cumsum(f) / sr
            y = np.zeros(hi - lo)
            for h in range(1, 13):  # uneven harmonics: an engine, not an organ
                y += rng.uniform(.4, 1) / h ** .8 * np.sin(h * ph + rng.uniform(0, 6.28))
            y *= 1 + .18 * np.sin(ph / 2)  # firing roughness at half the fundamental
            y = sosfilt(butter(2, 420, fs=sr, output="sos"), y)
            env = 1 / (1 + (1.5 * d) ** 2) * np.clip((4 - np.abs(d)) / 1.2, 0, 1)  # a pass-by curve, no crash and no hiss
            pan = np.clip(.5 + .4 * d * rng.choice([-1, 1]), .1, .9)
            y = y / y.std() * env * rng.uniform(.5, 1)
            out[lo:hi] += np.stack([y * np.sqrt(1 - pan), y * np.sqrt(pan)], 1)
    e = np.sqrt((out ** 2).mean(1))
    out *= 10 ** (db / 20) / np.sqrt((out[e > .3 * e.max()] ** 2).mean())
    # hum: the city as one steady low note of noise, drifting by a decibel or so over many seconds
    k = np.arange(0, n / sr + 12, 6.0)
    drift = np.interp(t, k, 10 ** (rng.uniform(-1, 1, len(k)) / 20))
    for c in (0, 1):
        h = sosfilt(butter(2, (45, 170), "band", fs=sr, output="sos"), rng.standard_normal(n))
        out[:, c] += h / h.std() * 10 ** (hum_db / 20) * drift
    return out
