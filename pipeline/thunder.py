"""One soft, distant peal of thunder: no crack, a slow low onset, a few overlapping rolls, a long decay.
Synthesised from its own fixed seed, so nothing else moves.
"""
import numpy as np
from scipy.signal import butter, sosfilt


ROLLS = ((0.0, .7, 1.5, .75, 150), (1.1, .5, 1.3, 1.0, 120), (2.3, .8, 1.8, .6, 100), (3.7, .9, 2.2, .4, 80))


def peal(sr, db, seed, seconds=9.0, rolls=ROLLS, body_lev=.22, body_band=(120, 320)):
    rng = np.random.default_rng(seed)
    n = int(seconds * sr)
    t = np.arange(n) / sr
    out = np.zeros((n, 2))
    # rolls: (start, rise, decay, level, cutoff). Distance means later rolls are darker.
    for start, rise, decay, lev, cut in rolls:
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
    body = sosfilt(butter(2, body_band, "band", fs=sr, output="sos"), rng.standard_normal((n, 2)), axis=0)
    shape = np.interp(t, [0, 1.2, 3.2, seconds], [0, 1, .5, 0])
    out += body_lev * body / body.std() * shape[:, None]
    out = sosfilt(butter(2, 32, "high", fs=sr, output="sos"), out, axis=0)
    out *= np.clip((seconds - t) / 2.5, 0, 1)[:, None] * np.clip(t / .1, 0, 1)[:, None]
    e = np.sqrt((out ** 2).mean(1))
    return out * 10 ** (db / 20) / np.sqrt((out[e > .3 * e.max()] ** 2).mean())


# 2k, director on mix a: "i can't hear the thunder. there needs to be a reasonable thud. not loud. rolling." The first peal sat
# below 150 Hz, under the bed and the doof. THUD: a 70 ms onset for the thud, cutoffs up to 650 Hz so speakers carry it, five rolls
# each darker and longer than the last. Used as strike(sr, db, rolls=THUD, body_lev=.5, crack_db=-6, seconds=12.0).
THUD = ((0.0, .07, .9, 1.0, 650), (0.5, .3, 1.4, .8, 480), (1.6, .5, 1.9, .75, 360), (3.0, .7, 2.4, .55, 260), (4.8, .9, 2.8, .35, 180))


def strike(sr, db, seed=1853, delay=1.6, seconds=11.0, rolls=None, crack_db=-1.0, body_lev=.22):
    """2k: 'A crackling flash of lightning ... thunder - not distant, not close. A basso rumble.' A ripping crack with the flash
    (dense: thousands of tiny grains, smoothed, never separate clicks; the flicker's clicks read as a typewriter), then after
    `delay` a nearer, heavier peal: quicker onset, brighter first roll, a longer low tail. db is the rumble's level; the crack sits 1 dB under it."""
    from scipy.signal import fftconvolve
    rng = np.random.default_rng(seed); n = int(seconds * sr); t = np.arange(n) / sr; out = np.zeros((n, 2))
    L = .55; m = int(L * sr); u = np.arange(m) / sr
    rate = 9000 * np.exp(-u / .16) * (1 + .8 * np.sin(2 * np.pi * u / .11) ** 2)          # bursts inside the rip
    g = (rng.random(m) < rate / sr) * rng.standard_normal(m)
    k = int(.002 * sr); g = np.convolve(g, np.hanning(k), "same")                       # each grain 2 ms, edges soft
    g = g + .35 * rng.standard_normal(m) * np.exp(-u / .12)
    g *= np.clip(u / .004, 0, 1) * np.exp(-u / .22)
    g = sosfilt(butter(2, (180, 3800), "band", fs=sr, output="sos"), g)
    ir = rng.standard_normal((int(2.2 * sr), 2)) * np.exp(-np.arange(int(2.2 * sr)) / sr * 2.0)[:, None]
    ir = sosfilt(butter(2, 2500, fs=sr, output="sos"), ir, axis=0); ir /= np.sqrt((ir ** 2).sum(0))
    c = np.stack([fftconvolve(g, ir[:, j]) for j in (0, 1)], 1) * 1.4; c[:m] += np.stack([g * .45, g * .55], 1) * .55
    crack_rms = np.sqrt((c[np.sqrt((c ** 2).mean(1)) > .3 * np.sqrt((c ** 2).mean(1)).max()] ** 2).mean())
    k_ = min(len(c), n); out[:k_] += c[:k_] / crack_rms * 10 ** ((db + crack_db) / 20)
    near = rolls or ((0.0, .35, 1.6, 1.0, 260), (0.9, .45, 1.6, .9, 190), (2.2, .7, 2.2, .7, 140), (3.8, .9, 2.8, .45, 100))
    r = peal(sr, db, seed + 1, seconds=seconds - delay, rolls=near, body_lev=body_lev, body_band=(120, 320) if body_lev == .22 else (90, 450)); i = int(delay * sr); out[i:i + len(r)] += r
    return out


def roll(sr, db, seed=1854, seconds=6.0, bright=False):
    """2k, director on mix b: "it's a crash. i want a rolling, liquid sound. a line of dialog, by the storm." No crack, no thud:
    a smooth swell that rolls for about a line's length. Liquid = the rumble's colour glides: four low bands (70-420 Hz) whose
    weights drift on slow, smooth curves, so the sound surges and turns over rather than hitting."""
    rng = np.random.default_rng(seed); n = int(seconds * sr); t = np.arange(n) / sr
    out = np.zeros((n, 2))
    bands = ((40, 110, 1.0), (90, 190, .8), (160, 300, .55), (260, 420, .3))
    if bright:   # 2k mix e, director: "i still can't hear that thunder. i want it to be a feature." Body up to 900 Hz so any speaker carries it
        bands = ((40, 110, 1.0), (90, 190, .9), (160, 300, .8), (260, 480, .45))   # mix f: the 420-900 band read as a crash: gone
    for lo, hi, w in bands:
        k = np.arange(0, seconds + 1, .35)                                  # slow knots: surges, not flutter
        drift = np.interp(t, k, rng.uniform(.2, 1, len(k)))
        from scipy.signal import fftconvolve; h = np.hanning(int(.25 * sr)); drift = fftconvolve(drift, h / h.sum(), "same")
        shared = rng.standard_normal(n)
        for c in (0, 1):
            x = sosfilt(butter(2, (lo, hi), "band", fs=sr, output="sos"), .8 * shared + .6 * rng.standard_normal(n))
            out[:, c] += w * x / x.std() * drift
    env = np.interp(t, [0, 1.1, 2.2, 3.4, seconds], [0, .85, 1, .6, 0]) ** 1.5   # swells in, rolls, dies away
    if bright:   # a longer roll: two surges, the second turning over as she speaks, then a long fall
        env = np.interp(t, [0, .9, 2.0, 3.0, 4.2, 5.4, seconds], [0, .8, 1, .7, .85, .5, 0]) ** 1.5
    out *= env[:, None]
    out = sosfilt(butter(2, 32, "high", fs=sr, output="sos"), out, axis=0)
    e = np.sqrt((out ** 2).mean(1))
    return out * 10 ** (db / 20) / np.sqrt((out[e > .3 * e.max()] ** 2).mean())


def boom(sr, db, seed=1855, seconds=5.0):
    """2k mix f, director on mix e: "it still sounds like a crash. i want a boom in there." A tonal boom, not noise: a deep
    sine falling 72 -> 36 Hz over a second, soft-clipped so its harmonics (to ~300 Hz) carry on small speakers, a little dark
    rumble inside it, then a long, dark room around it. db = level of its first second."""
    from scipy.signal import fftconvolve
    rng = np.random.default_rng(seed); n = int(seconds * sr); t = np.arange(n) / sr
    f = 36 + 36 * np.exp(-t / .45); ph = 2 * np.pi * np.cumsum(f) / sr
    y = np.sin(ph) * np.exp(-t / 1.1) * np.clip(t / .012, 0, 1)
    y = np.tanh(2.2 * y) / np.tanh(2.2)                                                       # harmonics, not hiss
    rum = sosfilt(butter(2, (40, 160), "band", fs=sr, output="sos"), rng.standard_normal(n)); y += .25 * rum / rum.std() * np.exp(-t / .8) * np.abs(y).max()
    ir = rng.standard_normal((int(3.0 * sr), 2)) * np.exp(-np.arange(int(3.0 * sr)) / sr * 1.6)[:, None]
    ir = sosfilt(butter(2, 500, fs=sr, output="sos"), ir, axis=0); ir /= np.sqrt((ir ** 2).sum(0))
    out = np.stack([fftconvolve(y, ir[:, j])[:n] for j in (0, 1)], 1) * .9 + np.stack([y, y], 1) * .8
    out = sosfilt(butter(2, 28, "high", fs=sr, output="sos"), out, axis=0)
    out *= np.clip((seconds - t) / 1.0, 0, 1)[:, None]
    return out * 10 ** (db / 20) / np.sqrt((out[:sr] ** 2).mean())


def real(sr, db, file, from_s, seconds=11.0, lowpass=1000):
    """2k, director: 'the storm still sounds a bit staticky. can we make real thunder? ... a realist, distant peal of thunder,
    not bins being rolled on concrete.' A recorded peal (public domain, Wikimedia Commons; takes/2026-12-19-thunder-sources),
    cut from from_s (1 s before its onset), low-passed (distance, and it takes out the rain), high-passed 30 Hz, 0.5 s in,
    3 s out. db = gain in dB on the recording as cut (picked in takes/2026-12-19-e5-thunder-audition, candidate 2)."""
    import soundfile as sf
    from pathlib import Path
    x, r = sf.read(Path(__file__).resolve().parent.parent / file); assert r == sr and x.ndim == 2
    i0 = int(from_s * sr); x = x[i0:i0 + int(seconds * sr)]
    x = sosfilt(butter(2, 30, "high", fs=sr, output="sos"), sosfilt(butter(4, lowpass, fs=sr, output="sos"), x, axis=0), axis=0)
    t = np.arange(len(x)) / sr
    return x * (np.clip(t / .5, 0, 1) * np.clip((seconds - t) / 3.0, 0, 1))[:, None] * 10 ** (db / 20)
