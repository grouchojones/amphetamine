"""E3 (project Ep2), 2026-12-18: 'I remember I have an injury.' 1 dB down (director: 'just a touch too loud'), set in scene 2d's cue list
(-21.7 -> -22.7) and the scene re-rendered (takes/2026-12-18-ep2-s2d-mix-j; differs from mix-i only inside the line). Edited into the locked
master-o, never re-rendered: the difference new - old added where scene 2d sits in the master, at the gain it has there (fitted on the line's voice stem).
    python takes/2026-12-18-ep2-master-p/build/splice.py
"""
import json, hashlib, numpy as np, soundfile as sf
from scipy.signal import fftconvolve
O = "takes/2026-12-18-ep2-master-p"; SR = 44100; sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
SRC = "takes/2026-12-17-ep2-master-o/amphetamine-ep2-master.wav"; OLD = "takes/2026-12-17-ep2-s2d-mix-i/scene.wav"; NEW = "takes/2026-12-18-ep2-s2d-mix-j/scene.wav"
y, _ = sf.read(SRC); a, _ = sf.read(OLD); b, _ = sf.read(NEW); assert len(a) == len(b)
i0, i1 = int(5 * SR), int(40 * SR); A = a[i0:i1]
k = int(np.argmax(fftconvolve(y.mean(1), A.mean(1)[::-1], "valid"))); off = k - i0
# the beat under 2d in the master biases a whole-scene fit; the gain comes from the line's own voice stem (rp-lines re-render of mix-i, bit-identical)
L = "takes/2026-12-17-rp-lines-ep2-s2d-mix-i"; r = json.load(open(L + "/manifest.json", encoding="utf-8"))["lines"][9]; assert r["file"].endswith("S2D-07-t04.wav")
zs = np.load(f"{L}/lines/09-G.npy").astype(float); W_ = y[off + r["sample"]:off + r["sample"] + len(zs)]; g = float((W_ * zs).sum() / (zs * zs).sum()); res = 10 * np.log10(((W_ - g * zs) ** 2).mean() / (W_ ** 2).mean())
d = (b - a) * g; nz = np.flatnonzero(np.abs(d).max(1) > 0); s0, s1 = nz[0], nz[-1] + 1
z = y.copy(); z[off + s0:off + s1] += d[s0:s1]
W = f"{O}/amphetamine-ep2-master.wav"; sf.write(W, z, SR, subtype="PCM_16")
q = np.flatnonzero((np.round(z * 32767) != np.round(y * 32767)).any(1))
R = {"run": O.split("/")[-1], "source": SRC, "source_sha256": sha(SRC), "old_scene": OLD, "new_scene": NEW, "scene_2d_at_s": round(off / SR, 3), "gain": round(g, 5),
     "stem_fit_residual_db_rel": round(float(res), 1), "changed_span_s": [round(q[0] / SR, 3), round((q[-1] + 1) / SR, 3)], "length_s": round(len(z) / SR, 3), "output_sha256": sha(W), "tool": f"{O}/build/splice.py"}
json.dump(R, open(f"{O}/manifest.json", "w"), indent=2); print(R)
