"""Promo (trailer) cut from the locked keeper. Director's outline, 2026-12-05: cold open with the Woman (to 'dressed as one',
director cut 'What we think we become...'); the Ghost's intro whole, 'There's safety in numbers' to 'distant house music'; the Man's entrance to 'What's this?'; a blurb with house music beneath; sirens; hard cut.

  python pipeline/promo.py --blurb takes/<run>/<take>.wav --label promo-a

Everything but the blurb is cut from the keeper continuous by time (word times from Fish ASR of its first 200 s).
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).parent))
import door  # noqa: E402
import sfx  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--source", default="takes/2026-12-03-stitch-l/continuous.wav")
ap.add_argument("--blurb", required=True); ap.add_argument("--blurb-db", type=float, default=-19.0)
ap.add_argument("--music-db", type=float, default=-24.0); ap.add_argument("--siren-db", type=float, default=-27.0)
ap.add_argument("--doof-db", type=float, default=-24.0); ap.add_argument("--label", required=True)
a = ap.parse_args()

x, sr = sf.read(ROOT / a.source)
# (source start, source end, fade in, fade out, gap after): seconds in the keeper
CUTS = [
    (112.30, 122.45, .40, .25, .3),   # a beat of doof (the end of her dance, the door shutting), then the Woman: "You know, it's not like it seems." ... "I'm not really a tart, just dressed as one."
    (38.60, 98.90, .50, .80, -.60),   # overlaps the Man's start by 0.6 s: a crossfade on the beat, not a dip    # a long beat (the keeper's own room before the Ghost, 6 s; a siren passes), then the Ghost:
                                      # "There's safety in numbers..." through "...the sound of distant house music."
    (154.70, 162.45, .40, .08, 0.0),  # the Man: hubbub, "Sorted!", slam, "What's this?"
]
# The Ghost -> Man join must keep the beat (the director heard it stutter after "house music"): the keeper's pieces were
# rendered separately, so their music grids differ. The Man's start was searched in 5 ms steps over one beat for the
# steadiest beat across the crossfade (onset-flux autocorrelation at one beat over the 7 s spanning the join): best
# 154.82-154.87 s; worst 154.45-154.55, where a whole-beat rule had put it.
CUTS[2] = (154.85,) + CUTS[2][1:]


def fade(y, fi, fo):
    y = y.copy(); i, o = int(fi * sr), int(fo * sr)
    if i: y[:i] *= np.linspace(0, 1, i)[:, None]
    if o: y[-o:] *= np.linspace(1, 0, o)[:, None]
    return y


marks, t, placed = {}, 0.0, []
for k, (s0, s1, fi, fo, gap) in enumerate(CUTS):
    y = fade(x[int(s0 * sr):int(s1 * sr)], fi, fo); marks[k] = t; placed.append((int(round(t * sr)), y)); t += len(y) / sr + gap
t = max(i / sr + len(y) / sr for i, y in placed)
voice = np.zeros((int(t * sr) + 1, 2))
for i, y in placed: voice[i:i + len(y)] += y     # overlap-add
t_ghost_music = marks[1] + (96.9 - CUTS[1][0])        # "house music": the music rises out of his line
t_man = marks[2]; t_end_man = t

b, bsr = sf.read(ROOT / a.blurb); b = b if b.ndim > 1 else np.stack([b, b], 1); assert bsr == sr
b = b / np.sqrt((b ** 2).mean()) * 10 ** (a.blurb_db / 20)
t_blurb = t_end_man + 1.6                         # a beat on "What's this?" with the music up
t_siren = t_blurb + len(b) / sr + 1.0
SIREN = 8.0; t_cut = t_siren + 6.2                 # cut while the siren is still fading: a blackout, not a sunset
T0M = CUTS[1][0] - marks[1] + 0.192                # the house music's bed time at promo time 0 (see below)
t_cut = np.ceil((t_cut + T0M) / door.BEAT) * door.BEAT - T0M   # ...on a kick, so the doof-doof takes over in time
n = int((t_cut) * sr)

out = np.zeros((n, 2)); out[:len(voice)] += voice[:n]
out[int(t_blurb * sr):int(t_blurb * sr) + len(b)] += b[:max(0, n - int(t_blurb * sr))]

# house music after "What's this?", under the blurb and the siren. None under the keeper: its own music already rises out of
# "distant house music" and runs under the Man (one beat grid, joined on a whole beat); a second layer there flammed.
rng = np.random.default_rng(1998)
# phase-lock to the keeper: its house music sits on one absolute 124 bpm grid. Measured by cross-correlating kick envelopes
# against door.music: keeper time T plays bed time T + 0.192 s (94-99 s, under "distant house music"; 0.21 elsewhere).
# Unlocked, the two kicks flammed after "house music".
m = door.music(n, sr, T0M, rng); m = m / np.sqrt((m ** 2).mean()) * 10 ** (a.music_db / 20)
tt = np.arange(n) / sr
env = np.interp(tt, [0, t_end_man - .2, t_end_man + .8, t_blurb, t_blurb + len(b) / sr, t_siren + 1, t_cut],
                [0, 0, 1.1, .55, .55, 1, 1])
out += m * env[:, None]

# the bed's distant house music under her (ambience-c music + bass, found in the keeper by cross-correlation: stem time =
# keeper time - 63.74, gain 0.674, r 0.80) carries on past her cut and fades through the beat instead of stopping dead
BED_LAG, BED_GAIN, BED_FADE = 63.74, 0.674, 5.0
amb = sum(sf.read(ROOT / "takes/2026-11-30-ambience-c" / f"stem-{k}.wav")[0] for k in ("music", "bass")); amb = amb if amb.ndim > 1 else np.stack([amb, amb], 1)
s_end = CUTS[0][1]; xf = CUTS[0][3]; t0 = marks[0] + (s_end - CUTS[0][0]) - xf           # promo time where her fade-out starts
k0 = int((s_end - xf - BED_LAG) * sr); L = int((xf + BED_FADE) * sr)
tail = amb[k0:k0 + L] * BED_GAIN
w = np.minimum(np.linspace(0, (xf + BED_FADE) / xf, L), 1) * np.clip(np.linspace((xf + BED_FADE) / BED_FADE, 0, L), 0, 1)
i = int(t0 * sr); out[i:i + L] += tail * w[:, None]
i = int((marks[1] + .2) * sr); out[i:i + int(8 * sr)] += sfx.siren_pass(sr, a.siren_db, seconds=8.0, t_pass=3.2)[:n - i]   # in the beat before the Ghost
out[int(t_siren * sr):] += sfx.siren_pass(sr, a.siren_db, seconds=SIREN, t_pass=3.0)[:n - int(t_siren * sr)]
out[-int(.005 * sr):] *= np.linspace(1, 0, int(.005 * sr))[:, None]   # 5 ms: a cut, without a click
# director: "finish with doof doof". The music and siren stop dead on a kick; the play's beat from below carries on alone
# for two bars, the last thud left to die, then silence.
DOOF_BEATS = 8
doof = sfx.doof(sr, a.doof_db, seconds=DOOF_BEATS * door.BEAT + 1.2, settle_db=0.0, hold=(0.0, 99.0, 100.0))
# director on promo i: "it cuts out with a crack. can it fade to black?" (the last thud was truncated 20 ms in, and the fade
# never applied to the mono doof). Now: four beats at full, then a slow cosine fade to nothing over the rest and the last decay.
r = np.arange(len(doof)) / sr; f0, f1 = 4 * door.BEAT, len(doof) / sr
env = np.where(r < f0, 1.0, .5 + .5 * np.cos(np.pi * np.clip((r - f0) / (f1 - f0), 0, 1)))
doof = doof * (env[:, None] if doof.ndim > 1 else env)
doof = doof if doof.ndim > 1 else np.stack([doof, doof], 1)
out = np.concatenate([out, doof, np.zeros((int(2.0 * sr), 2))])       # then silence
peak = np.abs(out).max(); g = min(1.0, .89 / peak); out *= g

d = ROOT / "takes" / f"2026-12-05-{a.label}"; d.mkdir(parents=True, exist_ok=True)
sf.write(d / "promo.wav", out, sr, subtype="PCM_24")
H = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
json.dump({"run": d.name, "tool": "pipeline/promo.py", "tool_sha256": H(__file__), "source": a.source, "source_sha256": H(ROOT / a.source),
           "blurb": a.blurb, "blurb_db": a.blurb_db, "music_db": a.music_db, "siren_db": a.siren_db, "cuts": CUTS,
           "times_s": {"ghost": marks[1], "man": t_man, "blurb": t_blurb, "siren": t_siren, "cut": t_cut}, "gain": g, "length_s": len(out) / sr},
          open(d / "manifest.json", "w", encoding="utf-8"), indent=2)
print(d / "promo.wav", round(len(out) / sr, 1), "s", {k: round(v, 1) for k, v in {"ghost": marks[1], "man": t_man, "blurb": t_blurb, "siren": t_siren, "cut": t_cut}.items()})
