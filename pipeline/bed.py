"""Placeholder sound bed: gusting wind, traffic swells in the pauses, house music welling up before B6.
Everything is synthesised here from a fixed seed. The voice is not processed, only summed.
    python pipeline/bed.py takes/<assembly run> --label mix-a [--wind-db -40] [--music-db -24]
"""
import argparse, datetime, hashlib, json
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
from wind import moan
from traffic import cars as car_passes
ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser(); ap.add_argument("run", type=Path); ap.add_argument("--label", required=True)
ap.add_argument("--wind-db", type=float, default=-35); ap.add_argument("--music-db", type=float, default=-21); ap.add_argument("--melody-db", type=float, default=-31); ap.add_argument("--bass-db", type=float, default=-25); ap.add_argument("--horn-db", type=float, default=-36); ap.add_argument("--engine-db", type=float, default=-33); ap.add_argument("--melody-at", type=float, default=None, help="time of the word house, s; default 4.18 s into B6"); ap.add_argument("--traffic-db", type=float, default=-27)
ap.add_argument("--breath-len", type=float, default=.52, help="where B5's breath ends, s into B5; the music enters there"); ap.add_argument("--dj-in", type=float, default=None, help="director 2026-12-10: the house comes in DJ-style out of the theme: its grid starts this many s after B5 ends, builds over --dj-beats, then the bass drops in (the swap)"); ap.add_argument("--dj-beats", type=int, default=8); ap.add_argument("--house-fade", type=float, default=None, help="with --dj-pre: no DJ mix; the theme has ended, and the house (kick, bass and all) simply fades in from below over this many s"); ap.add_argument("--dj-pre", type=float, default=None, help="director 2026-12-10 (b): the DJ mix happens before B5: the house grid starts this many s before B5, builds over --dj-beats, bass swap, then the house fades down under B5 and wells again in the B5-B6 gap"); ap.add_argument("--clean", action="store_true", help="band-limited stabs, full drum decays, no hats, steeper filters, dithered output")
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

# the hissing wind above is superseded; its draws are kept so the layers after it do not change
W, gusts = moan(n, sr, a.wind_db, SEED + 10)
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
# the noise swells above read as surf and are superseded; their draws are kept so later layers do not change
T = car_passes(n, sr, centres, a.traffic_db, SEED + 20)
T *= np.clip(t / 2, 0, 1)[:, None] * np.clip((n / sr - t) / 4, 0, 1)[:, None]

# music: 124 bpm kick, off-beat hat, two-chord minor stabs; then low-passed and reverberated (next room)
beat = 60 / 124; dry = np.zeros(n); kl = np.arange(int(.35 * sr)) / sr
kick = np.sin(2 * np.pi * (48 * kl + 9 * (1 - np.exp(-kl * 28)))) * np.exp(-kl * 9)
if a.clean:
    kl = np.arange(int(.7 * sr)) / sr; kick = np.sin(2 * np.pi * (48 * kl + 9 * (1 - np.exp(-kl * 28)))) * np.exp(-kl * 9) * np.minimum(1, kl / .004) * np.clip((.7 - kl) / .1, 0, 1)
hat = hp(rng.standard_normal(int(.06 * sr)), 6000) * np.exp(-np.arange(int(.06 * sr)) / sr * 60) * .25
def add(x, at):
    i = int(at * sr)
    if 0 <= i < n: dry[i:i + len(x)] += x[:n - i]
def stab(fs, d=.3):
    s = np.arange(int(d * sr)) / sr
    if a.clean:  # additive, band-limited: no aliasing and no hard edges
        y = sum(np.sin(2 * np.pi * f * h * s) / h * (4 / np.pi) for f in fs for h in (1, 3, 5, 7) if f * h < 1200)
        return y * np.exp(-s * 9) * .10 * np.minimum(1, s / .006) * np.clip((d - s) / .06, 0, 1)
    return sum(np.sign(np.sin(2 * np.pi * f * s)) for f in fs) * np.exp(-s * 9) * .10
A, F = [110, 164.8, 220, 261.6], [87.3, 130.8, 174.6, 220]
# the beat grid starts on the end of B5's breath: 0.54 s of breath cut in, less the assembly's 0.02 s trim
m0 = at["B5"] - a.dj_pre if a.dj_pre is not None else (at["B5"] + a.breath_len if a.dj_in is None else b6 - gap["B5"] + a.dj_in); a.melody_at = a.melody_at if a.melody_at is not None else b6 + 4.18
for k in range(int((n / sr - m0) / beat)):
    add(kick, m0 + k * beat)
    if not a.clean: add(hat, m0 + (k + .5) * beat)
    if k % 2: add(stab(A if (k // 8) % 2 == 0 else F), m0 + (k + .5) * beat)
ir = rng.standard_normal((int(1.8 * sr), 2)) * np.exp(-np.arange(int(1.8 * sr)) / sr * 3.2)[:, None]
wet = np.stack([fftconvolve(dry, ir[:, c])[:n] for c in (0, 1)], 1)
body = lp(wet, 380) * .75 / np.sqrt((wet ** 2).mean()) + lp(np.stack([dry] * 2, 1), 240) * .35 / np.sqrt((dry ** 2).mean())
M = rms(body, a.music_db)
# enters after B5's breath, stays under the line, wells up over the B5-B6 gap, then comes forward and runs on
b5e = b6 - gap["B5"]
env = np.interp(t, [m0, m0 + .6, b5e, b6 - .6, b6 + 1, b7 - .5, len(v) / sr, len(v) / sr + 3, len(v) / sr + 9, n / sr],
                [0, .22, .35, 1, .6, .55, .7, 1.5, 1.2, 0])
if a.dj_in is not None:   # out of the theme: in from nothing over dj_beats, full at the swap, then as before from B6
    sw = m0 + a.dj_beats * beat
    env = np.interp(t, [m0, sw - .05, sw, b6 - .6, b6 + 1, b7 - .5, len(v) / sr, len(v) / sr + 3, len(v) / sr + 9, n / sr],
                    [0, .7, 1, 1, .6, .55, .7, 1.5, 1.2, 0]) * (t >= m0)
if a.dj_pre is not None:   # theme -> house in the open space; full for a bar; then down under B5 as before, welling again in the B5-B6 gap
    sw = m0 + a.dj_beats * beat; b5s = at["B5"]
    if a.house_fade is not None: sw = m0 + a.house_fade
    env = np.interp(t, [m0, sw - .05, sw, b5s - 1, b5s + 1, b5e, b6 - .6, b6 + 1, b7 - .5, len(v) / sr, len(v) / sr + 3, len(v) / sr + 9, n / sr],
                    [0, (.98 if a.house_fade is not None else .7), 1, 1, .3, .35, 1, .6, .55, .7, 1.5, 1.2, 0]) * (t >= m0)
if a.clean: M = sosfilt(butter(4, 900, fs=sr, output="sos"), M, axis=0); M = rms(M, a.music_db)
M *= env[:, None]
# top line: somber melodic-trance swell. A detuned pad on the backing's two chords, no attacks, opening slowly
# and closing again, with an original long-note line of soft sines inside it. Enters around "house".
k0 = round((a.melody_at - m0) / beat / 8) * 8; first = a.melody_at - 2.5; pad = np.zeros((n, 2)); lead = np.zeros(n)
rng3 = np.random.default_rng(SEED + 2)
hz = lambda note: 440 * 2 ** ((note - 69) / 12)
def soft(x, up, down):  # raised-cosine in and out, so chords melt into each other
    m, u, d = len(x), int(up * sr), int(down * sr)
    e = np.ones(m); e[:u] = .5 - .5 * np.cos(np.pi * np.arange(u) / u); e[-d:] *= .5 + .5 * np.cos(np.pi * np.arange(d) / d)
    return x * e
def place(buf, x, at_):
    i = int(at_ * sr)
    if i < n: buf[i:i + len(x)] += x[:n - i]
for k in range(-2, int((n / sr - m0) / beat / 8) - k0 // 8 + 1):  # one chord per 8 beats, as the bass
    block = k0 // 8 + k
    if block < 0: continue
    chord = (45, 57, 64, 71, 72) if block % 2 == 0 else (41, 57, 60, 64, 69)  # Am(add9), Fmaj7
    m = int((8 * beat + 2.4) * sr); s_ = np.arange(m) / sr
    for note in chord:
        for ch in (0, 1):
            y = np.zeros(m)
            for _ in range(3):
                f = hz(note) * (1 + rng3.uniform(-.004, .004)); ph = rng3.uniform(0, 2 * np.pi)
                y += sum(np.sin(h * (2 * np.pi * f * s_ + ph)) / h for h in range(1, 8) if f * h < 4000)
            place(pad[:, ch], soft(y, 2.2, 2.4), m0 + block * 8 * beat - 1.2)
LINE = [(0, 76, 5), (5, 74, 3), (8, 72, 6), (14, 71, 2), (16, 72, 4), (20, 69, 4), (24, 71, 5), (29, 72, 3)]
for rep in range(4):
    for b, note, d in LINE:
        when_ = m0 + (k0 + rep * 32 + b) * beat
        if when_ < a.melody_at - .6: continue
        s_ = np.arange(int((d * beat + .9) * sr)) / sr
        y = np.sin(2 * np.pi * hz(note) * s_ + .25 * np.sin(2 * np.pi * 4.6 * s_) * np.minimum(1, s_)) + .18 * np.sin(4 * np.pi * hz(note) * s_)
        place(lead, soft(y, .5, .9), when_)
dark, bright = lp(lp(pad, 350), 350), lp(pad, 1400)
opening = np.interp(t, [a.melody_at - 2, b7 + 2, len(v) / sr + 2, n / sr], [0, .35, .6, .1])[:, None]
pad = dark * (1 - opening) + bright * opening
lead = np.stack([lp(lead, 1600)] * 2, 1)
wash = np.stack([fftconvolve(pad[:, c] / pad.std() + .35 * lead[:, c] / lead.std(), ir[:, c])[:n] for c in (0, 1)], 1)
if a.clean: wash, pad, lead = [sosfilt(butter(4, 1500, fs=sr, output="sos"), q_, axis=0) for q_ in (wash, pad, lead)]
L = wash / wash.std() * .75 + .4 * pad / pad.std() + .1 * lead / lead.std()
on = (t > a.melody_at + 2) & (t < len(v) / sr + 4)
L = L / np.sqrt((L[on] ** 2).mean()) * 10 ** (a.melody_db / 20)
L *= np.interp(t, [a.melody_at - 2.5, a.melody_at + 1.5, b7 + 4, len(v) / sr + 2, n / sr], [0, .7, .85, 1, 0])[:, None]
# bass: off-beat root notes following the stabs, entering with the swell so B5's gaps keep their air
bs = np.zeros(n)
for k in range(int((n / sr - m0) / beat)):
    f = 55.0 if (k // 8) % 2 == 0 else 43.65
    for off, d, vol in ((.5, .42, 1), (.75, .2, .55)):
        i = int((m0 + (k + off) * beat) * sr); m = int(d * beat * sr)
        if i + m > n: continue
        s_ = np.arange(m) / sr; y = np.sin(2 * np.pi * f * s_) + .5 * np.sin(4 * np.pi * f * s_) + .2 * np.sin(6 * np.pi * f * s_)
        bs[i:i + m] += vol * y * np.minimum(1, s_ / .008) * np.clip((m / sr - s_) / .03, 0, 1)
B = np.stack([lp(bs, 260)] * 2, 1); B = B / np.sqrt((B ** 2).mean()) * 10 ** (a.bass_db / 20)
if a.dj_pre is not None: B *= np.interp(t, [(m0 if a.house_fade is not None else sw - .01), sw + .03, b5s - 1, b5s + 1, b5e, b6 - .6, b6 + 1, b7, len(v) / sr, len(v) / sr + 3, n / sr - 2, n / sr], [0, 1, 1, 0, 0, 1, .65, .6, .75, 1.3, 1.1, 0])[:, None]   # swap in, out under B5, back in the gap
elif a.dj_in is None: B *= np.interp(t, [b5e, b6 - .6, b6 + 1, b7, len(v) / sr, len(v) / sr + 3, n / sr - 2, n / sr], [0, 1, .65, .6, .75, 1.3, 1.1, 0])[:, None]
else: B *= np.interp(t, [sw - .01, sw + .03, b6 + 1, b7, len(v) / sr, len(v) / sr + 3, n / sr - 2, n / sr], [0, 1, .65, .6, .75, 1.3, 1.1, 0])[:, None]   # the bass swap

# city at dawn, opening only: far horns and a slow engine pass, on their own random source
rng2 = np.random.default_rng(SEED + 1); ir2 = rng2.standard_normal((int(2.2 * sr), 2)) * np.exp(-np.arange(int(2.2 * sr)) / sr * 2.6)[:, None]
HORNS = [(.7, .35, (370, 466), .25), (1.25, .16, (370, 466), .25), (3.1, .7, (311, 392), .75), (at["B2"] - .75, .22, (392, 494), .2), (at["B2"] + 4.6 + .3, .4, (330, 415), .8)]
H = np.zeros((n, 2)); horn_at = []
for when_, d, fs, pan in HORNS:
    s_ = np.arange(int(d * sr)) / sr; y = sum(np.sign(np.sin(2 * np.pi * f * s_)) for f in fs) * np.minimum(1, s_ / .03) * np.clip((d - s_) / .06, 0, 1)
    i = int(when_ * sr); e = np.zeros(n); e[i:i + len(y)] = y[:max(0, n - i)]; horn_at.append(round(when_, 2))
    far = np.stack([fftconvolve(lp(e, 1100), ir2[:, c])[:n] for c in (0, 1)], 1)
    H += far * np.array([1 - pan, pan]) * 2
H = H / np.sqrt((H[np.abs(H).sum(1) > .3 * np.abs(H).sum(1).max()] ** 2).mean()) * 10 ** (a.horn_db / 20)
E = np.zeros((n, 2))
for c, w, f0 in [(2.2, 1.6, 52), (6.2, 2.2, 44)]:
    f = f0 * (1 - .04 * np.tanh((t - c) / w)); ph = 2 * np.pi * np.cumsum(f) / sr
    y = lp(sum(np.sin(k * ph) / k for k in range(1, 9)), 330) * np.exp(-((t - c) / w) ** 2); pan = np.clip(.5 + .25 * (t - c) / w, .15, .85)
    E += np.stack([y * np.sqrt(1 - pan), y * np.sqrt(pan)], 1)
E = E / np.sqrt((E[np.abs(E).sum(1) > .3 * np.abs(E).sum(1).max()] ** 2).mean()) * 10 ** (a.engine_db / 20)
mix = W + T + M + L + B + H + E; mix[:len(v)] += v[:, None]; g = 0.97 / max(.97, np.abs(mix).max()); mix *= g
dith = lambda x: x if not a.clean else x + (np.random.default_rng(7).random(x.shape) - np.random.default_rng(8).random(x.shape)) / 32768
sf.write(out / "soliloquy-bed.wav", dith(mix), sr, subtype="PCM_16")
# stems at the mix's own gain, so they sum to it; "ambience" is everything but voice and melody
stems = {"wind": W, "traffic": T, "music": M, "bass": B, "horns": H, "engines": E, "melody": L}
stems["ambience"] = W + T + M + B + H + E
for name, x in stems.items(): sf.write(out / f"stem-{name}.wav", dith(x * g), sr, subtype="PCM_16")
(out / "manifest.json").write_text(json.dumps({"run": out.name, "tool": "pipeline/bed.py", "assembly": man["run"],
    "assembly_sha256": hashlib.sha256(src.read_bytes()).hexdigest(), "seed": SEED, "wind_db": a.wind_db, "music_db": a.music_db,
    "clean": a.clean, "tail_s": TAIL, "pre_s": PRE, "traffic_db": a.traffic_db, "traffic_at_s": [round(float(c), 1) for c in centres], "gust_peaks_at_s": gusts, "music_at_s": round(m0, 2), "dj_in": a.dj_in, "dj_beats": a.dj_beats, "dj_pre": a.dj_pre, "house_fade": a.house_fade, "dj_swap_s": (round(float(sw), 3) if (a.dj_in is not None or a.dj_pre is not None) else None), "bass_db": a.bass_db, "horn_db": a.horn_db, "engine_db": a.engine_db, "horns_at_s": horn_at, "melody_db": a.melody_db, "melody_first_note_s": round(first, 2), "tool_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "overall_gain_applied": round(float(g), 4), "voice_processing": "none"}, indent=2) + "\n")
r = lambda x: round(float(20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)), 1)
s = lambda a_, b_: slice(int(a_ * sr), int(b_ * sr))
print("gain", round(g, 3), "dur", round(n / sr, 1), "b6", b6, "b7", b7, "gusts", gusts, "traffic", [round(float(c), 1) for c in centres])
print("wind lulls/gusts p10,p90 1s", np.percentile([r(W[s(i, i + 1)]) for i in range(int(n / sr) - 4)], [10, 90]), "traffic open", r(T[s(1, 4)]), "music swell", r(M[s(b6 - 1.5, b6)]), "under B6", r(M[s(b6 + 1, b7 - 1)]), "tail", r(M[s(len(v) / sr + 1, len(v) / sr + 6)]), "voice B6", r(v[s(b6, b6 + 4.5)]))
print("music in", round(m0, 2), "melody first note", round(first, 2), "melody under B6 end", r(L[s(b6 + 4, b7)]), "music under B5", r(M[s(m0 + 1, b5e)]), "tail", r(L[s(len(v) / sr + 1, len(v) / sr + 6)]))
print("melody end B6", r(L[s(b6 + 4, b7)]), "bass B6", r(B[s(b6 + 1, b7)]), "bass tail", r(B[s(len(v) / sr + 1, len(v) / sr + 6)]), "horn", horn_at, r(H[s(3, 4)]), "engine", r(E[s(1, 4)]), "B1 voice", r(v[s(at["B1"], at["B1"] + 2.9)]))
