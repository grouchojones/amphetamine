"""Render pass, decisions 1 and 3 (director 2026-12-17), on the Ghost re-gain copies (takes/2026-12-17-render-pass-regain):
  1. credits: one regional gain from the theme's entry to the end (voice and theme together, so their balance is kept), so the credits
     voice lines sit at the dialogue-gated programme loudness (target 0, tolerance +-1 LU);
  3. the whole file to -16 LUFS integrated, then a true-peak limiter (4x oversampled, look-ahead, no overshoot) at -1.0 dBTP; repeated
     until both hold. 44.1 kHz 16-bit WAV. Measured with ffmpeg ebur128 throughout; raw summaries in raw/.
    python takes/2026-12-18-render-pass-masters/build/loudness.py
"""
import json, re, subprocess, hashlib, numpy as np, soundfile as sf
from scipy.signal import resample_poly
from scipy.ndimage import minimum_filter1d, uniform_filter1d
O = "takes/2026-12-18-render-pass-masters"; RG = "takes/2026-12-17-render-pass-regain"; sr = 44100; TARGET, CEIL = -16.0, -1.0
EP = {"E1": ("takes/2026-12-05-promo-k/transcript.srt", None, None), "E2": ("takes/2026-12-16-ep1-close-c/transcript.srt", 251.1, 254.1),
      "E3": ("takes/2026-12-17-ep2-master-o/transcript.srt", 164.18, 167.18), "E4": ("takes/2026-12-17-e4-master-j/transcript.srt", 339.19, 342.19)}
H = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
def eb(x, tag):
    p = f"{O}/seg/{tag}.wav"; sf.write(p, x.astype(np.float32), sr, subtype="FLOAT")
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", p, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    raw = r[r.rfind("Summary:"):].strip(); open(f"{O}/raw/{tag}.txt", "w").write(raw + "\n")
    g = lambda k: float(re.search(k + r":\s+(-?[\d.]+|-inf)", raw).group(1)); return {"I": g(r"I"), "LRA": g(r"LRA"), "TP": g(r"Peak")}, raw
def spans(p, cred):
    out = []
    for b in open(p, encoding="utf-8").read().strip().split("\n\n"):
        L = b.strip().split("\n"); a, e = [sum(float(x) * k for x, k in zip(t.strip().replace(",", ".").split(":"), (3600, 60, 1))) for t in L[1].split("-->")]
        if re.match(r"[A-Z]+:", " ".join(L[2:])): out.append((a, e, cred is not None and a >= cred - .5))
    return [(a, e) for a, e, c in out if not c], [(a, e) for a, e, c in out if c]
cut = lambda x, S: np.concatenate([x[int(a * sr):int(e * sr)] for a, e in S])
def limit(x, ceil_db):
    up = np.stack([resample_poly(x[:, c], 4, 1) for c in range(2)], 1); pk = np.abs(up).max(1).reshape(-1, 4).max(1)[:len(x)]
    r = np.minimum(1, 10 ** (ceil_db / 20) / np.maximum(pk, 1e-9)); g = r
    for L in (int(.005 * sr), int(.05 * sr)): g = uniform_filter1d(minimum_filter1d(g, 2 * L + 1), L)   # every averaged value <= r at the peak: no overshoot
    g = np.minimum(g, r); return x * g[:, None], float(20 * np.log10(g.min()))
import os; ONLY = os.environ.get("ONLY")   # e.g. ONLY=E2: redo one episode, keep the others' results
rep = json.load(open(f"{O}/loudness.json"))["episodes"] if ONLY else {}
for ep, (sp, theme, cred) in EP.items():
    if ONLY and ep != ONLY: continue
    x, _ = sf.read(f"{RG}/{ep}-regain.wav"); dl, cv = spans(sp, cred); R = {"source": f"{RG}/{ep}-regain.wav", "source_sha256": H(f"{RG}/{ep}-regain.wav")}
    if cred is not None:   # 1. credits region
        d, _ = eb(cut(x, dl), f"{ep}-pre-dialogue"); c, _ = eb(cut(x, cv), f"{ep}-pre-credits-voice"); h = d["I"] - c["I"]
        ramp = np.clip((np.arange(len(x)) / sr - (theme - .25)) / .5, 0, 1); x = x * (1 + (10 ** (h / 20) - 1) * ramp)[:, None]
        R["credits_gain_db"] = round(h, 2); R["credits_gain_from_s"] = [round(theme - .25, 2), round(theme + .25, 2)]
    gain = 0.0
    for it in range(6):   # 3. whole-file gain, then the limiter; until -16 +-0.05 and TP <= -1.0
        y = x * 10 ** (gain / 20); y, gr = limit(y, CEIL - .15); y = np.round(np.clip(y, -1, 32767 / 32768) * 32767) / 32767
        m, _ = eb(y, f"{ep}-iter"); err = TARGET - m["I"]
        if abs(err) < .05 and m["TP"] <= CEIL: break
        gain += err if abs(err) >= .05 else 0; gain -= .05 if m["TP"] > CEIL else 0
    out = f"{O}/{ep}-master.wav"; sf.write(out, y, sr, subtype="PCM_16"); y, _ = sf.read(out)
    R.update(out=out, out_sha256=H(out), whole_gain_db=round(gain, 2), limiter_max_reduction_db=round(gr, 2), iterations=it + 1)
    txt = [f"#### {ep}  {out}"]
    for lab, seg in [("whole", y)] + ([(f"programme 0-{theme:.2f}", y[:int(theme * sr)]), (f"credits {cred:.2f}-end", y[int(cred * sr):])] if cred else []) + [("dialogue-gated programme", cut(y, dl))] + ([("credits voice lines (music under)", cut(y, cv))] if cv else []):
        v, raw = eb(seg, f"{ep}-after-{re.sub(r'[^a-z0-9]+', '-', lab.lower()).strip('-')}"); R[lab] = v; txt.append(f"--- {lab}\n{raw}")
    rep[ep] = R; open(f"{O}/raw/{ep}-after.txt", "w", encoding="utf-8").write("\n\n".join(txt) + "\n")
    print(ep, {k: v for k, v in R.items() if k not in ("source", "source_sha256", "out_sha256")})
json.dump({"tool": f"{O}/build/loudness.py", "targets": {"integrated_lufs": TARGET, "true_peak_dbtp": CEIL, "credits_vs_dialogue_lu": "0 +-1"}, "episodes": rep}, open(f"{O}/loudness.json", "w"), indent=1)
