"""The Man's entrance: the house theme swells in full, holds under his shouting, and fades into the Woman's first line.
    python pipeline/entrance_mix.py --take T.wav --hold 2.24 --line 2.8 --label entrance-a
The exchange take is untouched but for one gain (the performers were generated together, so they stay together).
--hold: seconds into the take where he stops shouting. --line: where her first word starts.
"""
import argparse, datetime, hashlib, json
from pathlib import Path
import numpy as np
import soundfile as sf
import door
ROOT = door.ROOT; sr = 44100
ap = argparse.ArgumentParser(); ap.add_argument("--take", required=True); ap.add_argument("--hold", type=float, required=True); ap.add_argument("--line", type=float, required=True); ap.add_argument("--label", required=True)
ap.add_argument("--lead", type=float, default=5.0); ap.add_argument("--fade", type=float, default=1.6, help="from the end of the hold")
ap.add_argument("--voice-db", type=float, default=-17.0); ap.add_argument("--music-db", type=float, default=-18.0); ap.add_argument("--crowd-db", type=float, default=-28.0)
ap.add_argument("--ambience", default="takes/2026-11-30-ambience-c"); ap.add_argument("--bed-offset", type=float, default=60.0)
a = ap.parse_args(); out = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"; out.mkdir(exist_ok=False)
x, s = sf.read(ROOT / a.take); assert s == sr; x = x if x.ndim == 1 else x.mean(1)
e = np.sqrt((x[:len(x) // 441 * 441].reshape(-1, 441) ** 2).mean(1)); e = e[e > .2 * np.percentile(e, 95)]
vg = 10 ** (a.voice_db / 20) / np.sqrt((e ** 2).mean()); n = int((a.lead + len(x) / sr + 3) * sr); t = np.arange(n) / sr
voice = np.zeros(n); i = int(a.lead * sr); voice[i:i + len(x)] = x * vg
rng = np.random.default_rng(2024); M = door.rmsn(door.music(n, sr, a.bed_offset, rng), a.music_db) + door.rmsn(door.crowd(n, sr, rng), a.crowd_db)
h, end = a.lead + a.hold, a.lead + max(a.hold + a.fade, a.line + 1.0)
env = np.interp(t, [0, a.lead - 1.0, a.lead, h, end], [.04, .75, 1, 1, 0])
env = np.where(t > h, np.clip((end - t) / (end - h), 0, 1) ** 1.5, env)
M *= env[:, None]; o = int(a.bed_offset * sr)
bed = sum(sf.read(ROOT / a.ambience / f"stem-{k}.wav")[0][o:o + n] for k in ("wind", "traffic", "horns", "music", "bass"))
assert len(bed) == n; bed *= np.clip(np.minimum(t / .5, (n / sr - t) / 2), 0, 1)[:, None]
mix = voice[:, None] + M + bed; g = min(1, .97 / np.abs(mix).max()); mix *= g
sf.write(out / "entrance.wav", mix, sr, subtype="PCM_16"); sf.write(out / "stem-swell.wav", M * g, sr, subtype="PCM_16")
H = lambda p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
(out / "manifest.json").write_text(json.dumps({"run": out.name, "tool": "pipeline/entrance_mix.py", "tool_sha256": H("pipeline/entrance_mix.py"), "door_sha256": H("pipeline/door.py"), "args": vars(a), "take_sha256": H(a.take), "voice_gain": round(float(vg), 4), "final_gain": round(float(g), 4), "swell_s": {"full_from": a.lead, "hold_to": round(h, 2), "gone": round(end, 2), "her_first_word": round(a.lead + a.line, 2)}}, indent=2) + "\n")
r = lambda y: round(float(20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-9)), 1)
print(out.name, "len", round(n / sr, 1), "gain", round(float(g), 3), "swell", a.lead, round(h, 2), round(end, 2), "voice", r(voice[i:int(h * sr)] * g), "swell", r(M[i:int(h * sr)] * g), "peak", round(float(np.abs(mix).max()), 2))
