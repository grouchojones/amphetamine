"""Moaning wind: narrow bands of noise whose pitch glides up and down with long, smooth gusts.
Little hiss, so it does not read as surf. Own random source, so no other layer moves when it changes.
"""
import numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt


def moan(n, sr, db, seed):
    rng = np.random.default_rng(seed)
    t = np.arange(n) / sr
    dur = n / sr
    # gusts: raised-cosine, slow in and slower out, overlapping; they never shut off completely
    gust = np.full(n, .12); when, peaks = -3.0, []
    while when < dur:
        rise, fall, size = rng.uniform(2.5, 5), rng.uniform(3.5, 7), rng.uniform(.4, 1)
        d = t - when
        up, down = np.clip(d / rise, 0, 1), np.clip((d - rise) / fall, 0, 1)
        gust = np.maximum(gust, .12 + size * .88 * (.5 - .5 * np.cos(np.pi * up)) * (.5 + .5 * np.cos(np.pi * down)))
        peaks.append(round(float(when + rise), 1))
        when += rise + fall * rng.uniform(.6, 1.1)
    knots = np.arange(0, dur + 3, 1.7)
    out = np.zeros((n, 2))
    # voices: base pitch, glide with the gust, bandwidth Hz, level. Intervals are deliberately not a chord.
    for f0, glide, bw, lev in ((168, 95, 7, 1.0), (243, 150, 9, .6), (391, 210, 14, .22)):
        wander = np.interp(t, knots, rng.uniform(-.05, .05, len(knots)))
        f = (f0 + glide * gust) * (1 + wander)
        f = sosfiltfilt(butter(1, 1.2, fs=sr, output="sos"), f)
        ph = 2 * np.pi * np.cumsum(f) / sr
        k = 100  # build the slow noise at a low rate, then interpolate up
        m = n // k + 3
        lows = butter(2, bw, fs=sr / k, output="sos")
        for c in (0, 1):
            z = [np.interp(np.arange(n) / k, np.arange(m), sosfilt(lows, rng.standard_normal(m + 400))[400:]) for _ in (0, 1)]
            y = z[0] * np.cos(ph) - z[1] * np.sin(ph)
            out[:, c] += lev * y / y.std() * gust ** (1.2 if f0 < 200 else 1.8)
    # a little dark air beneath, for body only
    for c in (0, 1):
        air = sosfilt(butter(2, 240, fs=sr, output="sos"), rng.standard_normal(n))
        out[:, c] += .28 * air / air.std() * gust ** 1.5
    out = sosfilt(butter(2, 70, "high", fs=sr, output="sos"), out, axis=0)
    out = out / np.sqrt((out[gust > .5] ** 2).mean()) * 10 ** (db / 20)
    for c in (0, 1):  # room tone in the lulls
        r = sosfilt(butter(2, (100, 300), "band", fs=sr, output="sos"), rng.standard_normal(n))
        out[:, c] += r / r.std() * 10 ** (-52 / 20)
    return out, peaks
