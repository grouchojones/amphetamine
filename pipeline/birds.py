"""Synthesised birdsong for v5 (director, 2026-12-08): a single bird far off after "Occam's razor", a sparse dawn chorus
under the raid, and a single bird close after the blackout. Everything from a fixed seed; no recordings.

Two singers, modelled loosely on what sings first at a London dawn in summer:
  robin     - high, thin, wistful: phrases of short notes and slurred whistles, 2.5-7 kHz, quick changes of pitch.
  blackbird - lower and fluting: slow, mellow whistled notes, 1.4-3.2 kHz, a twittered tail on some phrases.
Each note is a sine with a pitch contour (sweep, slur or trill), a little second harmonic and a soft attack/decay.
Distance = level, a lowpass (air takes the top off) and more of a short diffuse tail.

    python pipeline/birds.py --label v5-bird-test      # a 30 s audition reel
"""
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve


def _note(sr, dur, f0, f1, kind, rng):
    n = int(dur * sr); t = np.arange(n) / sr; u = t / dur
    if kind == "sweep":
        f = f0 + (f1 - f0) * u
    elif kind == "slur":
        f = f0 + (f1 - f0) * (.5 - .5 * np.cos(np.pi * u))
    elif kind == "arch":
        f = f0 + (f1 - f0) * np.sin(np.pi * u)
    else:  # trill: fast pitch wobble around a gliding centre
        f = (f0 + (f1 - f0) * u) * (1 + .06 * np.sin(2 * np.pi * rng.uniform(28, 45) * t))
    ph = 2 * np.pi * np.cumsum(f) / sr
    y = np.sin(ph) + .12 * np.sin(2 * ph + .3)
    a = int(min(.012, dur / 3) * sr); d = int(min(.03, dur / 2) * sr)
    env = np.ones(n); env[:a] = np.linspace(0, 1, a) ** 1.5; env[n - d:] = np.linspace(1, 0, d) ** 2
    return y * env * (1 + .15 * np.sin(2 * np.pi * rng.uniform(3, 8) * t))


def phrase(sr, species, rng):
    """One sung phrase, mono, peak about 1."""
    out = []
    if species == "robin":
        for _ in range(rng.integers(5, 11)):
            dur = rng.uniform(.05, .17); f0 = rng.uniform(2200, 4800); f1 = np.clip(f0 * rng.uniform(.75, 1.3), 2000, 5400)   # director 2026-12-09: "the robin is bright" - a lower, softer range
            out += [_note(sr, dur, f0, f1, rng.choice(["sweep", "slur", "arch", "trill"], p=[.35, .3, .2, .15]), rng), np.zeros(int(rng.uniform(.02, .09) * sr))]
    else:  # blackbird
        for _ in range(rng.integers(3, 6)):
            dur = rng.uniform(.12, .38); f0 = rng.uniform(1400, 2900); f1 = np.clip(f0 * rng.uniform(.85, 1.25), 1300, 3300)
            out += [_note(sr, dur, f0, f1, rng.choice(["slur", "arch"]), rng) * rng.uniform(.6, 1), np.zeros(int(rng.uniform(.04, .12) * sr))]
        if rng.random() < .6:   # the twittered tail
            for _ in range(rng.integers(3, 7)):
                dur = rng.uniform(.025, .06); f0 = rng.uniform(4000, 6500)
                out += [_note(sr, dur, f0, f0 * rng.uniform(.8, 1.1), "sweep", rng) * .45, np.zeros(int(rng.uniform(.015, .04) * sr))]
    y = np.concatenate(out); return y / (np.abs(y).max() + 1e-9)


def place(y, sr, db, dist, pan, rng):
    """dist 0 (at the window) .. 1 (streets away): quieter, duller, more diffuse. Stereo out at db (peak-ish RMS of the song)."""
    y = sosfilt(butter(2, 6500 - 3500 * dist, fs=sr, output="sos"), y)   # duller: the top of the song taken off
    L = int(.9 * sr); ir = rng.standard_normal(L) * np.exp(-np.arange(L) / sr * (9 - 4 * dist))
    ir = sosfilt(butter(2, 6000 - 3000 * dist, fs=sr, output="sos"), ir); ir /= np.sqrt((ir ** 2).sum())
    wet = np.concatenate([fftconvolve(y, ir), [0.0]])[:len(y) + L]; dry = np.concatenate([y, np.zeros(L)])
    m = dry * (1 - .75 * dist) + wet * (.25 + .9 * dist)
    on = np.abs(y) > .05 * np.abs(y).max(); r = np.sqrt((y[on] ** 2).mean()) if on.any() else 1
    m = m * 10 ** (db / 20) / r
    l, rr = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    return np.stack([m * l * 1.41, m * rr * 1.41], 1)


def single(sr, db, dist, seed, species="robin", phrases=1, gap=(1.8, 3.2), pan=.2):
    """One bird singing `phrases` phrases with pauses: the far bird (dist ~.85), the close bird (dist ~.1)."""
    rng = np.random.default_rng(seed); parts = []
    for k in range(phrases):
        parts.append(phrase(sr, species, rng))
        if k < phrases - 1: parts.append(np.zeros(int(rng.uniform(*gap) * sr)))
    return place(np.concatenate(parts), sr, db, dist, pan, rng)


def chorus(sr, seconds, db, seed, density=.5, fade_in=6.0, fade_out=0.0):
    """A sparse dawn chorus: a few birds at different distances and sides, beginning one by one (density = phrases/s)."""
    rng = np.random.default_rng(seed); n = int(seconds * sr); out = np.zeros((n + 2 * sr, 2))
    birds = [("robin", .55, -.6), ("blackbird", .7, .5), ("robin", .85, .2), ("blackbird", .9, -.3), ("robin", .75, .8)]
    t = rng.uniform(.5, 2.0)
    while t < seconds:
        k = min(len(birds) - 1, int(rng.integers(0, 1 + min(len(birds) - 1, int(t / max(fade_in / len(birds), .1))))))
        sp, dist, pan = birds[k]
        z = place(phrase(sr, sp, rng), sr, db - 6 * dist + rng.uniform(-3, 1), dist, pan, rng)
        i = int(t * sr); m = min(len(z), len(out) - i); out[i:i + m] += z[:m]
        t += rng.exponential(1 / density) + .3
    env = np.clip(np.arange(len(out)) / sr / fade_in, 0, 1)
    if fade_out: env = env * np.clip((seconds - np.arange(len(out)) / sr) / fade_out, 0, 1)   # 2n: gone before "Banquo"
    return (out * env[:, None])[:n]


if __name__ == "__main__":
    import argparse, datetime, hashlib, json, soundfile as sf
    from pathlib import Path
    ROOT = Path(__file__).resolve().parent.parent; sr = 44100
    ap = argparse.ArgumentParser(); ap.add_argument("--label", required=True); a = ap.parse_args()
    o = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"; o.mkdir(exist_ok=False)
    wind = sf.read(ROOT / "takes/2026-11-30-ambience-c/stem-wind.wav")[0]
    reel = [("far", single(sr, -40, .85, 11, "robin", phrases=2)), ("chorus", chorus(sr, 14, -38, 12)), ("close", single(sr, -26, .1, 13, "robin", phrases=2))]
    parts, at = [], {}
    for name, z in reel:
        at[name] = round(sum(len(p) for p in parts) / sr, 2); parts += [z, np.zeros((int(1.5 * sr), 2))]
    y = np.concatenate(parts); w = wind[:len(y)] * .5; mix = y + w; mix *= min(1, .9 / np.abs(mix).max())
    sf.write(o / "birds.wav", mix, sr, subtype="PCM_16"); sf.write(o / "birds-dry.wav", y / max(1e-9, np.abs(y).max()) * .9, sr, subtype="PCM_16")
    (o / "manifest.json").write_text(json.dumps({"run": o.name, "tool": "pipeline/birds.py", "tool_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "reel": {"far robin (2 phrases)": at["far"], "dawn chorus (14 s)": at["chorus"], "close robin (2 phrases)": at["close"]}, "length_s": round(len(y) / sr, 2)}, indent=2) + "\n")
    print(o, at, round(len(y) / sr, 1))
