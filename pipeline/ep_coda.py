"""An episode's coda: the play's ending sound (scene 2n's coda: the doof back for a few bars, crossfading into the keening
night wind), with the wind held under the credits and fading as the curtain theme comes in. Same code and settings as
scene2a.py's coda; only the wind's length differs. Director 2026-12-10, Episode 1: 'between the words and the credits
could we have the same sound mix we have at the end of the play? a swell of beats'.
    python pipeline/ep_coda.py --wind-s 26.1 --gain 0.7205 --out takes/2026-12-10-ep1-master-theme/ep1-coda.wav
"""
import argparse, hashlib, json
from pathlib import Path
import numpy as np, soundfile as sf
import sfx
ROOT = Path(__file__).resolve().parent.parent; sr = 44100
ap = argparse.ArgumentParser(); ap.add_argument("--cues", default="direction/scene2n-cues-v5.json"); ap.add_argument("--wind-s", type=float, required=True)
ap.add_argument("--gain", type=float, required=True, help="2n's final gain times the episode's mastering gain, so the coda sits as it does at the play's end")
ap.add_argument("--no-wind", action="store_true", help="the beat only (its own 3 s fade), for an ending where the theme takes over from the beat")
ap.add_argument("--rise", type=float, default=None, help="the beat's rise, s (the play's coda: 0.3, a punch after the blackout)")
ap.add_argument("--out", required=True); a = ap.parse_args()
C = json.loads((ROOT / a.cues).read_text(encoding="utf-8")); CO = dict(C["coda"]); CO["wind_s"] = a.wind_s
if a.rise is not None: CO["doof_rise"] = a.rise
nd, nx, nw = (int(CO[k] * sr) for k in ("doof_s", "xfade", "wind_s")); Lc = nd + nx + nw
D = sfx.doof(sr, CO["doof_db"], seconds=(nd + nx) / sr, settle_db=0.0, hold=(CO.get("doof_rise", 1.0), max(1.5, CO.get("doof_rise", 1.0) + 1.0), max(2.0, CO.get("doof_rise", 1.0) + 1.5)))   # a rise of 1.5 s or more needs room before the hold ends (else its level reference is empty)
wo = int(CO["wind_offset"] * sr); Wd = sf.read(ROOT / C["ambience"] / "stem-wind.wav")[0][wo:wo + nx + nw] * 10 ** (CO["wind_gain_db"] / 20)
tw = np.arange(nx + nw) / sr; Wd = Wd * (np.clip(tw / (nx / sr), 0, 1) * np.clip(((nx + nw) / sr - tw) / CO["wind_fade"], 0, 1))[:, None]
co = np.zeros((Lc, 2)); co[:len(D)] += D
if not a.no_wind: co[nd:nd + len(Wd)] += Wd
co *= a.gain
out = ROOT / a.out; sf.write(out, co, sr, subtype="PCM_16")
H = lambda p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
(out.with_suffix(".json")).write_text(json.dumps({"tool": "pipeline/ep_coda.py", "tool_sha256": H("pipeline/ep_coda.py"), "sfx_sha256": H("pipeline/sfx.py"), "args": vars(a), "coda": CO,
    "length_s": round(Lc / sr, 3), "wind_starts_s": CO["doof_s"], "wind_alone_from_s": CO["doof_s"] + CO["xfade"]}, indent=2) + "\n")
print("coda", round(Lc / sr, 2), "s; wind alone from", CO["doof_s"] + CO["xfade"], "s; peak", round(float(np.abs(co).max()), 3))
