"""E2 (project Ep1), 2026-12-21, director's notes 1-2: 'Raise each a touch, nothing more. I want to keep the dynamic range, but they're
hard to hear. A small lift on each passage only; nothing else changes.' (1) the Ghost's quote 'What we think we become. The world is
everything that is the case.' (scene 1, line 3: S1-45-t01); (2) 'Can you hear it?' and the soliloquy that follows (scene 2a, lines 0-6:
S2-SOL-C-t05 and the murmured 'the city at night', S2-SOL-M-t02). An explicit exception the director made to the no-per-line-gain rule.
Edited into the locked pre-master (ep1-free-party), never re-rendered: each line's own stem (its placed voice with the room, exactly as
mixed) found in the master, its gain there fitted, and (10^(LIFT/20) - 1) x that added. The bed, the music and every other line untouched.
    python takes/2026-12-21-ep1-ghost-lift/build/lift.py
"""
import json, hashlib, numpy as np, soundfile as sf
from scipy.signal import fftconvolve
O = "takes/2026-12-21-ep1-ghost-lift"; sr = 44100; LIFT = 1.5; sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
SRC = "takes/2026-12-20-ep1-free-party/amphetamine-ep1-master.wav"
PICK = {"takes/2026-12-17-rp-lines-v5-scene1-ad": [3], "takes/2026-12-18-ep1-s2a-mix-o": [0, 1, 2, 3, 4, 5, 6]}
M, _ = sf.read(SRC); mm = M.mean(1); y = M.copy(); rep = []
for R, js in PICK.items():
    man = json.load(open(R + "/manifest.json", encoding="utf-8")); rows = man.get("lines") or man["parts"]
    n = sf.info(R + "/scene.wav").frames; Z = [np.load(f"{R}/lines/{i:02d}-{x['voice']}.npy").astype(float) for i, x in enumerate(rows)]
    V = np.zeros((n, 2))
    for x, z in zip(rows, Z): i = x["sample"]; kk = min(len(z), n - i); V[i:i + kk] += z[:kk]
    lag = int(np.argmax(fftconvolve(mm, V.mean(1)[::-1])[n - 1:len(mm) + n - 1])); w = M[lag:lag + n]; Vv = V[:len(w)]
    G = float((w * Vv).sum() / (Vv * Vv).sum()); sc = float((w * Vv).sum() / np.sqrt((w * w).sum() * (Vv * Vv).sum()))
    whole = sc > .5; print(R.split("-", 3)[-1], "scene ncc", round(sc, 3), "gain", round(G, 4), "(whole scene: each line at its own sample)" if whole else "(part: each line on its own)")
    for j in js:   # the scene's voices by correlation, then each line at its exact sample, at the scene's gain (as the render pass found them)
        r = rows[j]; assert r["voice"] == "G"; z = Z[j]
        if whole: k = lag + r["sample"]; w = M[k:k + len(z)]; g = G
        else:
            zm = z.mean(1); c = fftconvolve(mm, zm[::-1], "valid"); k = int(np.argmax(c)); w = M[k:k + len(z)]; g = float((w * z).sum() / (z * z).sum())
        q = float((w * z).sum() / np.sqrt((w * w).sum() * (z * z).sum()))
        res = w - g * z; red = 10 * np.log10((res ** 2).sum() / (w ** 2).sum())
        assert whole or q > .5, (R, j, q)
        y[k:k + len(z)] += (10 ** (LIFT / 20) - 1) * g * z
        rep.append({"scene": R, "line": j, "file": r["file"], "at_s": round(k / sr, 3), "len_s": round(len(z) / sr, 2), "gain_in_master": round(g, 4), "ncc": round(q, 3), "master_minus_line_db": round(red, 1)})
        print(R.split("-", 3)[-1], j, rep[-1]["at_s"], "g", rep[-1]["gain_in_master"], "ncc", rep[-1]["ncc"], "residual", rep[-1]["master_minus_line_db"], "dB")
W = f"{O}/amphetamine-ep1-master.wav"; sf.write(W, y, sr, subtype="PCM_16")
d = np.flatnonzero(np.abs(y - M).max(1) > 1.5 / 32768); runs = np.split(d, np.flatnonzero(np.diff(d) > sr) + 1)
json.dump({"run": O.split("/")[-1], "what": "E2: the Ghost's quote and the 'Can you hear it?' soliloquy each lifted %.1f dB (director's notes 2026-12-21, 1-2)" % LIFT,
           "source": SRC, "source_sha256": sha(SRC), "lift_db": LIFT, "lines": rep, "differs_s": [[round(r[0] / sr, 2), round(r[-1] / sr, 2)] for r in runs if len(r)],
           "tool": "takes/2026-12-21-ep1-ghost-lift/build/lift.py", "tool_sha256": sha(__file__), "output_sha256": sha(W)}, open(f"{O}/manifest.json", "w"), indent=2)
print("differs", [[round(r[0] / sr, 2), round(r[-1] / sr, 2)] for r in runs if len(r)])
