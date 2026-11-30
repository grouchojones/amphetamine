"""Intro over the city (wind, traffic, horns; no music), running into the soliloquy mix.
    python pipeline/intro_bed.py --verse V.wav --title T.wav --ambience takes/<ambience> --soliloquy takes/<mix> --label intro-b
Voice: trims, silence and 5 ms fades only. Silence is added inside the verse's own pauses (--breathe), never stretched speech.
"""
import argparse, datetime, hashlib, json
from pathlib import Path
import numpy as np
import soundfile as sf
from thunder import peal

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
for k in ("verse", "title", "ambience", "soliloquy", "label"):
    ap.add_argument("--" + k, required=True)
ap.add_argument("--lead", type=float, default=5.0)
ap.add_argument("--pause", type=float, default=2.5)
ap.add_argument("--breathe", type=float, default=0.5, help="extra seconds in pauses of 0.45 s or longer")
ap.add_argument("--tail", type=float, default=4.0)
ap.add_argument("--overlap", type=float, default=4.5, help="must stay under the soliloquy lead-in, so its voice is never faded")
ap.add_argument("--thunder-db", type=float, default=None, help="place one distant peal between verse and title")
ap.add_argument("--thunder-after", type=float, default=.7, help="seconds after the verse ends")
a = ap.parse_args()
sr = 44100
out = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"
out.mkdir(exist_ok=False)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def voice(path, breathe):
    x, s = sf.read(ROOT / path)
    assert s == sr and x.ndim == 1
    n = sr // 100
    db = 20 * np.log10(np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1)) + 1e-9)
    on = np.where(db > np.percentile(db, 95) - 45)[0]
    loud = np.where(db > np.percentile(db, 95) - 30)[0]
    lo, hi = max(0, on[0] - 2) * n, min(len(x), (on[-1] + 6) * n)
    r = np.linspace(0, 1, sr // 200)
    y = x[lo:hi].copy(); y[:len(r)] *= r; y[-len(r):] *= r[::-1]
    cuts = []
    for u, w in zip(loud, loud[1:]):
        if (w - u) * .01 >= .45 and breathe:
            # quietest point of the pause: insert the extra silence there, with fades
            k = u + int(np.argmin(db[u:w]))
            cuts.append(int(k * n - lo))
    z, last, at = [], 0, []
    for c in cuts:
        seg = y[last:c].copy(); f = np.linspace(1, 0, sr // 200)
        seg[-len(f):] *= f
        z += [seg, np.zeros(round(breathe * sr))]; last = c; at.append(round(c / sr, 2))
    seg = y[last:].copy()
    if cuts:
        seg[:len(r)] *= r
    z.append(seg)
    return np.concatenate(z), {"file": path, "sha256": sha(ROOT / path), "pauses_lengthened_at_s": at, "by_s": breathe}


verse, rv = voice(a.verse, a.breathe)
title, rt = voice(a.title, 0)
sp = np.concatenate([np.zeros(round(a.lead * sr)), verse, np.zeros(round(a.pause * sr)), title, np.zeros(round(a.tail * sr))])
g = json.loads((ROOT / a.soliloquy / "manifest.json").read_text())["overall_gain_applied"]
n = len(sp)
amb = sum(sf.read(ROOT / a.ambience / f"stem-{k}.wav")[0] for k in ("wind", "traffic", "horns"))
assert len(amb) >= n, "ambience shorter than intro"
if a.thunder_db is not None:
    p_ = peal(sr, a.thunder_db, 1851)
    i = round(a.lead * sr) + len(verse) + round(a.thunder_after * sr)
    thunder = np.zeros((n, 2)); m = min(len(p_), n - i); thunder[i:i + m] = p_[:m]
    sf.write(out / "stem-thunder.wav", thunder * g, sr, subtype="PCM_16")
    amb[:n] += thunder
    print("thunder", round(i / sr, 2), "title", round((round(a.lead * sr) + len(verse)) / sr + a.pause, 2))
t = np.arange(n) / sr
fade = np.minimum(1, t / 2) * np.sin(np.pi / 2 * np.clip((n / sr - t) / a.overlap, 0, 1))  # equal-power out
x = (amb[:n] * fade[:, None] + sp[:, None]) * g
sf.write(out / "intro-bed.wav", x, sr, subtype="PCM_16")
s = sf.read(ROOT / a.soliloquy / "soliloquy-bed.wav")[0]
k = round(a.overlap * sr)
assert a.overlap < json.loads((ROOT / a.soliloquy / "manifest.json").read_text())["pre_s"]
s[:k] *= np.sin(np.pi / 2 * np.arange(k) / k)[:, None]  # equal-power in: nothing starts at full level
j = np.zeros((n - k + len(s), 2))
j[:n] += x; j[n - k:] += s
peak = float(np.abs(j).max())
assert peak <= 1
sf.write(out / "opening.wav", j, sr, subtype="PCM_16")
(out / "manifest.json").write_text(json.dumps({
    "run": out.name, "tool": "pipeline/intro_bed.py", "tool_sha256": sha(__file__), "args": vars(a), "verse": rv, "title": rt,
    "stems": ["wind", "traffic", "horns"], "ambience_from": a.ambience, "soliloquy_from": a.soliloquy, "gain": g,
    "soliloquy_starts_s": round((n - k) / sr, 2)}, indent=2) + "\n")
print("verse", round(len(verse) / sr, 2), "lengthened", rv["pauses_lengthened_at_s"], "intro", round(n / sr, 1),
      "soliloquy at", round((n - k) / sr, 2), "opening", round(len(j) / sr, 1), "peak", round(peak, 3))
