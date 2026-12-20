"""Render pass, decision 4: per-line loudness of every voice from pre-mix stems (scene2a.py --line-stems re-renders, bit-identical to
the scenes used), placed into each episode master by cross-correlation + least-squares gain; each line measured with ffmpeg ebur128.
    python takes/2026-12-17-render-pass-lines/build/lines.py
"""
import json, re, subprocess, numpy as np, soundfile as sf
from scipy.signal import fftconvolve
O = "takes/2026-12-17-render-pass-lines"; sr = 44100
EP = {"E3": ("takes/2026-12-17-ep2-master-o/amphetamine-ep2-master.wav", ["ep2-s2b-mix-f", "ep2-s2c-mix-f", "ep2-s2d-mix-i"]),
      "E4": ("takes/2026-12-17-e4-master-j/amphetamine-e4-master.wav", ["e4-s2e-mix-k", "e4-s2f-mix-i", "s2g-mix-c", "e4-s2h-mix-h", "e4-s2i-mix-i", "s2j-mix-i"])}
def lufs(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    s = r[r.rfind("Summary:"):]; return float(re.search(r"I:\s+(-?[\d.]+|-inf)", s).group(1)), float(re.search(r"Peak:\s+(-?[\d.]+|-inf)", s).group(1))
out = {}
for ep, (wav, scenes) in EP.items():
    M, _ = sf.read(wav); mm = M.mean(1); rows = []
    for sc in scenes:
        R = f"takes/2026-12-17-rp-lines-{sc}"; man = json.load(open(R + "/manifest.json", encoding="utf-8")); n = sf.info(R + "/scene.wav").frames
        L = [(r, np.load(f"{R}/lines/{j:02d}-{r['voice']}.npy")) for j, r in enumerate(man["lines"])]
        V = np.zeros((n, 2))
        for r, z in L: i = r["sample"]; k = min(len(z), n - i); V[i:i + k] += z[:k]
        v = V.mean(1); c = fftconvolve(mm, v[::-1], mode="full")[len(v) - 1:]; lag = int(np.argmax(c[:len(mm) - 1]))
        seg = M[lag:lag + n]; Vv = V[:len(seg)]; g = float((seg * Vv).sum() / (Vv * Vv).sum())
        res = 10 * np.log10(((seg - g * Vv) ** 2).sum() / (seg ** 2).sum())
        print(ep, sc, "at", round(lag / sr, 3), "s gain", round(g, 4), "| master minus voices:", round(res, 1), "dB of the master there (the beat and room left)")
        for j, (r, z) in enumerate(L):
            p = f"{O}/seg/{ep}-{sc}-{j:02d}-{r['voice']}.wav"; sf.write(p, (g * z).astype(np.float32), sr, subtype="FLOAT"); I, P = lufs(p)
            rows.append({"ep": ep, "scene": sc, "line": j, "voice": r["voice"], "file": r["file"], "span_s": r.get("span_s"), "at_master_s": round((lag + r["sample"]) / sr, 2), "lufs": I, "tp": P, "scene_gain": round(g, 4), "scene_at_sample": lag})
    out[ep] = rows
json.dump(out, open(f"{O}/lines.json", "w"), indent=1)
for ep, rows in out.items():
    for v in "GMW":
        x = [r["lufs"] for r in rows if r["voice"] == v and r["lufs"] > -70]; print(ep, v, len(x), "lines | median", round(float(np.median(x)), 1), "| range", min(x), "to", max(x))
