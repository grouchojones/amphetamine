"""One soft, distant peal of thunder: no crack, a slow low onset, a few overlapping rolls, a long decay.
Synthesised from its own fixed seed, so nothing else moves.
"""
import numpy as np
from scipy.signal import butter, sosfilt


def peal(sr, db, seed, seconds=9.0):
    rng = np.random.default_rng(seed)
    n = int(seconds * sr)
    t = np.arange(n) / sr
    out = np.zeros((n, 2))
    # rolls: (start, rise, decay, level, cutoff). Distance means later rolls are darker.
    for start, rise, decay, lev, cut in ((0.0, .7, 1.5, .75, 150), (1.1, .5, 1.3, 1.0, 120),
                                         (2.3, .8, 1.8, .6, 100), (3.7, .9, 2.2, .4, 80)):
        d = t - start
        env = np.where(d < 0, 0, np.where(d < rise, .5 - .5 * np.cos(np.pi * np.clip(d / rise, 0, 1)), np.exp(-(d - rise) / decay)))
        # slow grumble inside each roll
        k = np.arange(0, seconds + 1, .16)
        grumble = np.interp(t, k, rng.uniform(.45, 1, len(k)))
        shared = rng.standard_normal(n)
        pan = rng.uniform(.35, .65)
        for c, w in ((0, 1 - pan), (1, pan)):
            x = .8 * shared + .6 * rng.standard_normal(n)  # wide but not two separate events
            x = sosfilt(butter(3, cut, fs=sr, output="sos"), x)
            out[:, c] += lev * np.sqrt(2 * w) * x / x.std() * env * grumble
    # a faint upper rumble so small speakers still hear it
    body = sosfilt(butter(2, (120, 320), "band", fs=sr, output="sos"), rng.standard_normal((n, 2)), axis=0)
    shape = np.interp(t, [0, 1.2, 3.2, seconds], [0, 1, .5, 0])
    out += .22 * body / body.std() * shape[:, None]
    out = sosfilt(butter(2, 32, "high", fs=sr, output="sos"), out, axis=0)
    out *= np.clip((seconds - t) / 2.5, 0, 1)[:, None] * np.clip(t / .1, 0, 1)[:, None]
    e = np.sqrt((out ** 2).mean(1))
    return out * 10 ** (db / 20) / np.sqrt((out[e > .3 * e.max()] ** 2).mean())
