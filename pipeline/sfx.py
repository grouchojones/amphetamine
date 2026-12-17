"""Synthesised cues for scene 2a, each from its own seed, stereo, levelled to an active RMS in dBFS.
siren: a 1990s British two-tone, far off, passing with a slight Doppler drop and a city echo.
siren_pass: the same two-tone passing close under the window (2j), real Doppler.
bark: a medium dog a street away, a few barks.  flicker: the ceiling light faltering, an electrical crackle and buzz.
"""
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve


def _lvl(x, db):
    e = np.sqrt((x ** 2).mean(1)); return x * 10 ** (db / 20) / np.sqrt((x[e > .3 * e.max()] ** 2).mean())


def _far(x, sr, rng, top, sec=1.8, decay=2.2, wet=.6):
    L = int(sec * sr); ir = rng.standard_normal((L, 2)) * np.exp(-np.arange(L) / sr * decay)[:, None]
    ir = sosfilt(butter(2, top, fs=sr, output="sos"), ir, axis=0); ir /= np.sqrt((ir ** 2).sum(0))
    d = sosfilt(butter(2, top, fs=sr, output="sos"), x)
    return np.stack([d * .5, d * .5], 1) * (1 - wet) + np.stack([fftconvolve(d, ir[:, c])[:len(d)] for c in (0, 1)], 1) * wet * 3


def siren(sr, db, seed=7001, seconds=11.0):
    rng = np.random.default_rng(seed); n = int(seconds * sr); t = np.arange(n) / sr
    hi, lo, half = 940.0, 705.0, .52                           # two notes, alternating
    f = np.where((t // half) % 2 == 0, hi, lo); k = int(.02 * sr); f = np.convolve(f, np.ones(k) / k, "same")
    f *= 1 - .035 * np.tanh((t - seconds * .55) / 1.6)          # passes, drops a little
    ph = 2 * np.pi * np.cumsum(f) / sr; y = sum(np.sin(h * ph) / h ** 1.2 for h in (1, 2, 3, 4, 5))
    env = np.exp(-((t - seconds * .55) / (seconds * .3)) ** 2) * np.clip(t / 1.5, 0, 1) * np.clip((seconds - t) / 1.5, 0, 1)
    x = _far(y * env, sr, rng, 1600); pan = np.interp(t, [0, seconds], [.25, .7])
    x = np.stack([x[:, 0] * np.sqrt(2 * (1 - pan)), x[:, 1] * np.sqrt(2 * pan)], 1); return _lvl(x, db)


def siren_pass(sr, db, seed=7011, seconds=14.0, v=18.0, D=18.0, t_pass=5.0):
    """The two-tone passing close: a source at v m/s along the street, D m from the window at its nearest, t_pass s in.
    Real propagation: each output sample hears the siren as emitted r/c earlier (the Doppler drop falls out of it), level 1/r,
    duller and wetter with distance, panned left to right with the car."""
    rng = np.random.default_rng(seed); c = 343.0; n = int(seconds * sr); t = np.arange(n) / sr
    tau = np.arange(-2.0, seconds, 1 / sr); x_ = v * (tau - t_pass); r = np.sqrt(x_ ** 2 + D ** 2)
    te = np.interp(t, tau + r / c, tau); xr = v * (te - t_pass); rr = np.sqrt(xr ** 2 + D ** 2)
    hi, lo, half = 940.0, 705.0, .52
    fe = np.where(((tau + 9.0) // half) % 2 == 0, hi, lo); k = int(.02 * sr); fe = np.convolve(fe, np.ones(k) / k, "same")
    ph = np.interp(te, tau, 2 * np.pi * np.cumsum(fe) / sr)
    y = sum(np.sin(h * ph) / h ** 1.2 for h in (1, 2, 3, 4, 5)) * (D / rr)
    near = np.clip(1 - (rr - D) / 90, 0, 1)                                    # 1 at the pass, 0 past ~110 m
    bright = sosfilt(butter(2, 5000, fs=sr, output="sos"), y); dull = sosfilt(butter(2, 1400, fs=sr, output="sos"), y)
    d = bright * near + dull * (1 - near)
    w = _far(d, sr, rng, 2200, decay=1.8, wet=1.0) / 3                         # the street's echo, always there
    pan = .5 + .45 * xr / rr; dry = np.stack([d * np.sqrt(2 * (1 - pan)), d * np.sqrt(2 * pan)], 1) * .5
    out = dry * (.35 + .65 * near)[:, None] + w * (.25 + .35 * (1 - near))[:, None]
    out *= (np.clip(t / .8, 0, 1) * np.clip((seconds - t) / 2.5, 0, 1))[:, None]
    return _lvl(out, db)


def bark(sr, db, seed=7002, times=(0, .38, 1.5, 1.85, 2.3)):
    rng = np.random.default_rng(seed); n = int((times[-1] + 2.5) * sr); y = np.zeros(n)
    for at in times:
        m = int(rng.uniform(.13, .2) * sr); s = np.arange(m) / sr; f0 = rng.uniform(380, 470) * (1 + .25 * np.exp(-s * 30)) * (1 - .3 * s / s[-1])
        ph = 2 * np.pi * np.cumsum(f0) / sr; v = sum(np.sin(h * ph) * np.exp(-h * .35) for h in range(1, 14))
        v = v * .7 + rng.standard_normal(m) * .9                                      # rough, half noise
        v = sosfilt(butter(2, (500, 1500), "band", fs=sr, output="sos"), v) + .5 * sosfilt(butter(2, (1800, 3200), "band", fs=sr, output="sos"), v)
        e = np.minimum(1, s / .008) * np.exp(-s * 12); i = int(at * sr); y[i:i + m] += v * e
    x = _far(y, sr, rng, 2000, decay=3.0, wet=.55); return _lvl(x * np.array([.75, 1.2]), db)


def flicker(sr, db, seed=7003, seconds=1.4):
    rng = np.random.default_rng(seed); n = int(seconds * sr); t = np.arange(n) / sr
    on = np.ones(n)
    for a_, b_ in ((.05, .09), (.17, .2), (.31, .42), (.55, .58)): on[(t > a_) & (t < b_)] = 0
    buzz = sum(np.sin(2 * np.pi * 100 * h * t) / h for h in (1, 2, 3, 5, 7)) * .25 * on * np.clip((seconds - t) / .4, 0, 1)
    crack = np.zeros(n)
    for a_ in (.05, .09, .17, .2, .31, .42, .55, .58):
        i = int(a_ * sr); m = int(.025 * sr); crack[i:i + m] += rng.standard_normal(m) * np.exp(-np.arange(m) / sr * 260) * 2
    x = sosfilt(butter(2, (90, 6000), "band", fs=sr, output="sos"), buzz + sosfilt(butter(2, 1500, "high", fs=sr, output="sos"), crack))
    return _lvl(np.stack([x * .9, x], 1), db)


def duck_env(n, sr, duck):
    """Dips in the beat (E4, 2f: the room goes quiet for the far bird; director 2026-12-17). duck = [[t0, db, in_s, hold_s, out_s], ...]
    in seconds from the beat's own start: a half-cosine down to db from t0, held, a half-cosine back up. 1.0 elsewhere."""
    e = np.ones(n)
    for t0, db, a, h, r in duck or []:
        g = 10 ** (db / 20); i0, i1, i2, i3 = (int(round(v * sr)) for v in (t0, t0 + a, t0 + a + h, t0 + a + h + r))
        for j0, j1, f in ((i0, i1, lambda u: 1 + (g - 1) * (.5 - .5 * np.cos(np.pi * u))), (i1, i2, lambda u: g + 0 * u), (i2, i3, lambda u: g + (1 - g) * (.5 - .5 * np.cos(np.pi * u)))):
            j0c, j1c = max(0, min(n, j0)), max(0, min(n, j1))
            if j1c > j0c: e[j0c:j1c] *= f((np.arange(j0c, j1c) - j0) / max(1, j1 - j0))
    return e


def doof(sr, db, seconds=80.0, seed=7006, bpm=124, settle_db=-7.0, hold=(2.0, 5.5, 8.0), cut=None, duck=None):
    """The beat from below: a kick felt through the floor, low and dull, with an industrial hum under it.
    Rises to full by hold[0], stays to hold[1], settles by settle_db at hold[2] under the talk. db = level at full."""
    rng = np.random.default_rng(seed); n = int(seconds * sr); t = np.arange(n) / sr; beat = 60 / bpm
    k = np.arange(int(.45 * sr)) / sr; kick = np.sin(2 * np.pi * (46 * k + 7 * (1 - np.exp(-k * 22)))) * np.exp(-k * 7)
    body = np.sin(2 * np.pi * 115 * k) * np.exp(-k * 25) * .35                       # the floor's thud, so small speakers hear it
    y = np.zeros(n)
    for b in np.arange(0, seconds, beat):
        i = int(b * sr); m = min(len(k), n - i); y[i:i + m] += (kick + body)[:m]
    y = sosfilt(butter(3, 160, fs=sr, output="sos"), y)
    hum = sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * a for f, a in ((50, 1), (100, .5), (150, .25), (200, .12)))
    hum *= 1 + .3 * np.sin(2 * np.pi * .13 * t); rum = sosfilt(butter(2, (28, 90), "band", fs=sr, output="sos"), rng.standard_normal(n))
    y = y + .22 * hum / np.sqrt((hum ** 2).mean()) * np.sqrt((y ** 2).mean()) + .35 * rum / rum.std() * np.sqrt((y ** 2).mean())
    env = np.interp(t, [0, hold[0], hold[1], hold[2], seconds - 3, seconds], [0, 1, 1, 10 ** (settle_db / 20), 10 ** (settle_db / 20), 0])
    x = np.stack([y, y * .97], 1) * env[:, None]
    full = x[int(hold[0] * sr):int(hold[1] * sr)]
    x = x * 10 ** (db / 20) / np.sqrt((full ** 2).mean())
    if duck: x = x * duck_env(len(x), sr, duck)[:, None]
    if cut is not None:   # 2n, the raid: the beat stops dead (mid-beat), 3 ms ramp so it is a cut, not a click
        i = int(cut * sr); r = int(.003 * sr); x[i:i + r] *= np.linspace(1, 0, r)[:len(x[i:i + r]), None]; x[i + r:] = 0
    return x


def buzz(sr, db, seed=7007, seconds=1.4):
    """The room light faltering, without clicks: a mains hum that stutters, every edge a 15 ms ramp, nothing above 2.5 kHz.
    (flicker's crack transients read as a distant typewriter; director 2026-12-02.)"""
    rng = np.random.default_rng(seed); n = int(seconds * sr); t = np.arange(n) / sr
    on = np.ones(n)
    for a_, b_ in ((.08, .16), (.27, .33), (.45, .6), (.74, .8)): on[(t > a_) & (t < b_)] = .15
    k = int(.015 * sr); on = np.convolve(on, np.ones(k) / k, "same") * np.clip((seconds - t) / .4, 0, 1) * np.clip(t / .03, 0, 1)
    hum = sum(np.sin(2 * np.pi * 100 * h * t + rng.uniform(0, 6)) / h for h in (1, 2, 3, 4, 5, 7))
    x = sosfilt(butter(4, 2500, fs=sr, output="sos"), sosfilt(butter(2, 70, "high", fs=sr, output="sos"), hum * on))
    return _lvl(np.stack([x * .9, x], 1), db)


def pour(sr, db, seed=7008, seconds=2.6):
    """She pours another Jack Daniel's: the bottle neck taps the glass, then a short pour - a trickle with bubbles whose
    pitch rises as the glass fills. Close, a little left (the Woman's side), a touch of the room."""
    rng = np.random.default_rng(seed); n = int(seconds * sr); t = np.arange(n) / sr; y = np.zeros(n)
    i = int(.15 * sr); m = int(.4 * sr); s = np.arange(m) / sr                                  # the clink
    y[i:i + m] += .45 * sum(a * np.sin(2 * np.pi * f * s) * np.exp(-s * d) for f, a, d in ((3150, 1, 75), (5230, .7, 110), (7410, .4, 150)))   # glass on glass: a short high tick (the first, ringing version read as a gong)
    p0, p1 = .45, 2.15; trick = sosfilt(butter(2, (900, 4200), "band", fs=sr, output="sos"), rng.standard_normal(n))   # the stream
    env = np.clip((t - p0) / .08, 0, 1) * np.clip((p1 - t) / .25, 0, 1); y += trick * env * .2
    for at in np.sort(rng.uniform(p0, p1 - .05, 34)):                                            # the bubbles, rising as it fills
        f0 = 480 + 520 * (at - p0) / (p1 - p0); m = int(.05 * sr); s = np.arange(m) / sr; i = int(at * sr)
        y[i:i + m] += rng.uniform(.25, .6) * np.sin(2 * np.pi * f0 * (1 + 1.5 * s) * s) * np.exp(-s * 70)
    x = _far(y, sr, rng, 7000, sec=.6, decay=9, wet=.25)
    return _lvl(x * np.array([1.25, .8]), db)


def click(sr, db, seed=7012):
    """2n: the light switch by the unseen door, offstage: a dry plastic snap, two transients 6 ms apart, a touch of room."""
    rng = np.random.default_rng(seed); n = int(.25 * sr); y = np.zeros(n)
    for d, a in ((0.0, 1.0), (.006, .55)):
        i = int(d * sr); k = np.arange(int(.012 * sr)); y[i:i + len(k)] += a * rng.standard_normal(len(k)) * np.exp(-k / (.0015 * sr))
    y = sosfilt(butter(2, (900, 6000), "band", fs=sr, output="sos"), y)
    L = int(.2 * sr); ir = rng.standard_normal(L) * np.exp(-np.arange(L) / sr * 30); y = y + .25 * fftconvolve(y, ir / np.sqrt((ir ** 2).sum()))[:n]
    y = y / np.abs(y).max() * 10 ** (db / 20); return np.stack([y * .8, y], 1)


def sirens_arrive(sr, db, seed=7013, seconds=16.0, n_cars=3, stop_at=None, off_at=None, duck=None, lead=3.0, v0=None, brake=1.6, dull=False):
    """2n: police cars arriving in the street below, one after another, each a two-tone that comes in along the street and
    stops under the window (decelerating, so the Doppler eases off) and keeps wailing, no two in step. stop_at: when each
    car pulls up (s). The wail holds to the end; fades in over each car's approach.
    v5 (director: "can both sets doppler in, as if they are arriving?"): lead = s of approach before t=0 (far off at the start),
    v0 = approach speed m/s, brake = s of braking (the Doppler lift eases off over it), dull = duller with distance. Defaults
    reproduce the locked scenes."""
    rng = np.random.default_rng(seed); n = int(seconds * sr); t = np.arange(n) / sr; out = np.zeros((n, 2))
    stop_at = stop_at or [3.0 + 2.2 * i for i in range(n_cars)]
    for i, ts in enumerate(stop_at):
        c = 343.0; D = 16.0 + 6 * i; u = rng.uniform(); v = (14.0 + 2 * u) if v0 is None else v0 * (1 + .08 * u); side = -1 if i % 2 else 1
        tau = np.arange(-lead, seconds, 1 / sr)
        x_ = np.where(tau < ts, side * (-v * (ts - tau) ** 2 / 2 / brake - 0), 0.0)        # brakes to a stop at x=0 by ts
        x_ = np.where(tau < ts - brake, side * (-v * (ts - brake - tau) - v * brake / 2), x_)
        r = np.sqrt(x_ ** 2 + D ** 2); te = np.interp(t, tau + r / c, tau); rr = np.interp(te, tau, r)
        hi, lo = 940.0 * (1 + .02 * i), 705.0 * (1 + .02 * i); half = .52 + .04 * i
        fe = np.where(((tau + rng.uniform(0, 1)) // half) % 2 == 0, hi, lo); k = int(.02 * sr); fe = np.convolve(fe, np.ones(k) / k, "same")
        ph = np.interp(te, tau, 2 * np.pi * np.cumsum(fe) / sr)
        y = sum(np.sin(h * ph) / h ** 1.2 for h in (1, 2, 3, 4, 5)) * (D / rr) * np.clip((te + lead) / 2.0, 0, 1)
        if dull:   # far off: only the low of the wail carries
            near = np.clip(1 - (rr - D) / 120, 0, 1)[:len(y)]; y = sosfilt(butter(2, 2600, fs=sr, output="sos"), y) * near + sosfilt(butter(2, 1100, fs=sr, output="sos"), y) * (1 - near)
        else:
            y = sosfilt(butter(2, 2600, fs=sr, output="sos"), y)
        if off_at:   # 2n: each siren switched off at off_at[i] s (80 ms), before the street's echo so its tail dies naturally
            y = y * np.clip((off_at[i] - t) / .08, 0, 1)
        w = _far(y, sr, rng, 2000, decay=1.8, wet=1.0) / 3; xr = np.interp(te, tau, x_); pan = .5 + .4 * xr / rr
        out += np.stack([y * np.sqrt(2 * (1 - pan)), y * np.sqrt(2 * pan)], 1) * .4 + w * .45
    out *= (np.clip(t / .5, 0, 1) * np.clip((seconds - t) / 1.5, 0, 1))[:, None]
    out = _lvl(out, db)
    if duck:   # 2n: (t0, t1, dB): faded down from t0 to t1 s after its start, and held there (after the level is set)
        out *= (10 ** (np.interp(t, [duck[0], duck[1]], [0, duck[2]]) / 20))[:, None]
    return out


def car_doors(sr, db, seed=7014, times=(0.0, 0.35, 0.9, 1.6)):
    """2n: car doors slamming in the street below: a heavy low thump with a short metallic latch, through the street's echo."""
    rng = np.random.default_rng(seed); n = int((max(times) + 2.0) * sr); y = np.zeros(n)
    for j, tm in enumerate(times):
        i = int(tm * sr); k = np.arange(int(.25 * sr)) / sr; a = .7 + .3 * rng.uniform()
        thump = np.sin(2 * np.pi * (70 + 30 * rng.uniform()) * k) * np.exp(-k * 28) + .5 * rng.standard_normal(len(k)) * np.exp(-k * 60)
        latch = np.zeros(len(k)); m = int(.004 * sr); latch[m:m + int(.03 * sr)] = rng.standard_normal(int(.03 * sr)) * np.exp(-np.arange(int(.03 * sr)) / (.004 * sr)) * .4
        y[i:i + len(k)] += a * (thump + sosfilt(butter(2, (1500, 4000), "band", fs=sr, output="sos"), latch))
    x = _far(y, sr, rng, 2400, sec=1.2, decay=3.0, wet=.55); return _lvl(x, db)


def door_slam(sr, db, seed=2024):
    """2n: the Man shuts the unseen door: the same party door that slammed behind him at his entrance (door.slam), heard
    from the room, offstage left. db = peak level."""
    import door
    y = door.slam(sr, np.random.default_rng(seed)); y = y if y.ndim > 1 else np.stack([y, y], 1)
    return y / np.abs(y).max() * 10 ** (db / 20)


def heaven_door(sr, db, seed=2026, slow=0.55, tail=7.0):
    """2n, the director: 'the door is the door of the anteroom to heaven, closing'. The party door's slam (door.slam), slowed
    and so deepened (slow x speed), closing into a vast dark space: a long tail (tail s), nothing above 3 kHz, the close sound
    heavy and near. db = peak level."""
    import door
    rng = np.random.default_rng(seed); y = door.slam(sr, rng, sec=1.6).mean(1)
    n = int(len(y) / slow); y = np.interp(np.arange(n) * slow, np.arange(len(y)), y)            # slower, lower
    y = sosfilt(butter(2, 3000, fs=sr, output="sos"), y)
    L = int(tail * sr); t = np.arange(L) / sr
    ir = rng.standard_normal((L, 2)) * (np.exp(-t * 6.9 / tail) * np.clip(t / .08, 0, 1))[:, None]  # -60 dB over the tail, a soft onset
    ir = sosfilt(butter(2, 1800, fs=sr, output="sos"), ir, axis=0); ir /= np.sqrt((ir ** 2).sum(0))
    m = len(y) + L; out = np.zeros((m, 2)); out[:len(y)] += np.stack([y, y], 1) * .8
    w = np.stack([fftconvolve(y, ir[:, c]) for c in (0, 1)], 1)[:m]; out[:len(w)] += w * 2.2
    out *= np.clip((m / sr - np.arange(m) / sr) / 1.5, 0, 1)[:, None]
    return out / np.abs(out).max() * 10 ** (db / 20)
