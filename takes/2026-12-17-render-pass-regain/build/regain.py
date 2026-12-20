"""Render pass, decision 4 (director 2026-12-17): re-gain the Ghost line by line, from pre-mix stems, in two registers:
  in scene: each line to (median per-line loudness of the Man and Woman in that episode) - 4 LU;
  narrator (the poem, title, trivia, dawn lines, the trailer's soliloquy and blurb): each line to the median of his narrator lines in that episode.
Masters are copied, never changed: new = old + sum over Ghost lines of (10^(delta/20) - 1) x (the line's stem as it sits in the master).
Stems: scene2a.py / scene.py --line-stems re-renders (bit-identical to the scenes used; each line found in the master by correlation, gain
by least squares), and for the dry narrator the source take's voiced segments matched in the master (build/match.py in render-pass-lines).
Every line measured with ffmpeg ebur128 before and after. Writes float WAVs (the loudness pass reads them).
    python takes/2026-12-17-render-pass-regain/build/regain.py          (ONLY=E2 ... to redo one episode)
E2 (2026-12-18): the dry master is ep1-close-d (her closing line W2Z-YT3-t04, director's pick), scene 2a stems from ep1-s2a-mix-n.
"""
import json, re, subprocess, hashlib, numpy as np, soundfile as sf
from scipy.signal import fftconvolve
O = "takes/2026-12-17-render-pass-regain"; P = "takes/2026-12-17-render-pass-lines"; sr = 44100; OFFSET = -4.0
H = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
EP = {"E1": ("takes/2026-12-05-promo-k/promo.wav", "takes/2026-12-05-promo-k/transcript.srt", ["takes/2026-12-17-rp-lines-scene1-ab"]),
      "E2": ("takes/2026-12-18-ep1-close-d/amphetamine-ep1-master.wav", "takes/2026-12-16-ep1-close-c/transcript.srt", ["takes/2026-12-17-rp-lines-v5-scene1-ad", "takes/2026-12-18-ep1-s2a-mix-n"]),
      "E3": ("takes/2026-12-17-ep2-master-o/amphetamine-ep2-master.wav", "takes/2026-12-17-ep2-master-o/transcript.srt", [f"takes/2026-12-17-rp-lines-{s}" for s in ("ep2-s2b-mix-f", "ep2-s2c-mix-f", "ep2-s2d-mix-i")]),
      "E4": ("takes/2026-12-17-e4-master-j/amphetamine-e4-master.wav", "takes/2026-12-17-e4-master-j/transcript.srt", [f"takes/2026-12-17-rp-lines-{s}" for s in ("e4-s2e-mix-k", "e4-s2f-mix-i", "s2g-mix-c", "e4-s2h-mix-h", "e4-s2i-mix-i", "s2j-mix-i")])}
def lufs(x):
    p = f"{O}/tmp.wav"; sf.write(p, x.astype(np.float32), sr, subtype="FLOAT")
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", p, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.search(r"I:\s+(-?[\d.]+|-inf)", r[r.rfind("Summary:"):]).group(1))
def srt(p):
    out = []
    for b in open(p, encoding="utf-8").read().strip().split("\n\n"):
        L = b.strip().split("\n"); a = sum(float(x) * k for x, k in zip(L[1].split("-->")[0].strip().replace(",", ".").split(":"), (3600, 60, 1))); m = re.match(r"([A-Z]+):\s*(.*)", " ".join(L[2:]))
        if m: out.append((a, m.group(1)[0], m.group(2)))
    return out
NARR = json.load(open(f"{P}/lines-e1e2.json"))
import os; ONLY = os.environ.get("ONLY")   # e.g. ONLY=E2: redo one episode, keep the others' results
report = {k: v for k, v in json.load(open(f"{O}/regain.json"))["episodes"].items()} if ONLY else {}
for ep, (wav, sp, scenes) in EP.items():
    if ONLY and ep != ONLY: continue
    M, _ = sf.read(wav); M = M if M.ndim > 1 else np.stack([M, M], 1); mm = M.mean(1); T = srt(sp); lines = []
    for R in scenes:   # exact stems: the scene by correlation, then each line refined (+-20 ms) and fitted on its own
        man = json.load(open(R + "/manifest.json", encoding="utf-8")); rows = man.get("lines") or man["parts"]; n = sf.info(R + "/scene.wav").frames
        Z = [np.load(f"{R}/lines/{j:02d}-{r['voice']}.npy").astype(float) for j, r in enumerate(rows)]
        V = np.zeros((n, 2))
        for r, z in zip(rows, Z): i = r["sample"]; k = min(len(z), n - i); V[i:i + k] += z[:k]
        lag = int(np.argmax(fftconvolve(mm, V.mean(1)[::-1])[n - 1:len(mm) + n - 1])); w = M[lag:lag + n]; Vv = V[:len(w)]
        G = float((w * Vv).sum() / (Vv * Vv).sum()); sc = float((w * Vv).sum() / np.sqrt((w * w).sum() * (Vv * Vv).sum()))
        if sc > .5:   # the whole scene is in this master: one gain for the scene, each line at its own exact sample
            place = [(lag + r["sample"], G, None) for r in rows]
        else:         # only part of it (the trailer cuts scene 1): find each line on its own, keep those that are there, the scene's gain from them
            place = []
            for z in Z:
                zm = z.mean(1); c = fftconvolve(mm, zm[::-1])[len(zm) - 1:len(mm)]; k = int(np.argmax(c)); w_ = M[k:k + len(z)]
                q = float((w_ * z).sum() / np.sqrt((w_ * w_).sum() * (z * z).sum())); place.append((k, float((w_ * z).sum() / (z * z).sum()), q))
            Gs = [g for _, g, q in place if q > .5]; G = float(np.median(Gs)) if Gs else 0; place = [(k, G, q) for k, g, q in place]
        print(ep, R.split("/")[-1], "scene ncc", round(sc, 3), "gain", round(G, 4))
        for j, ((at, g, q), r, z) in enumerate(zip(place, rows, Z)):
            if q is not None and q <= .5: continue   # not in this master
            w_ = M[at:at + len(z)]; ncc = float((w_ * z).sum() / np.sqrt((w_ * w_).sum() * (z * z).sum()))
            c = [s for s in T if s[1] == r["voice"] and abs(s[0] - at / sr) < 1.6]; txt = min(c, key=lambda s: abs(s[0] - at / sr))[2] if c else "(part of an exchange line)"
            lines.append({"t": round(at / sr, 2), "voice": r["voice"], "text": txt, "src": f"{R.split('/')[-1]} line {j}", "how": "exact stem", "ncc": round(ncc, 3), "gain": round(g, 4), "at": at, "z": g * z})
    for r in NARR.get(ep, []):   # the dry narrator: matched source segments (outside the scenes above)
        if r["voice"] != "G" or not r.get("segments") or any(abs(l["t"] - r["t"]) < .4 and l["voice"] == "G" and l["how"] == "exact stem" for l in lines): continue
        segs = []
        for s in r["segments"]:
            name = s["src"]; f = {**{p["file"].split("/")[-1]: p["file"] for p in json.load(open("takes/2026-12-06-ep1-rough-b/manifest.json"))["parts"]}, "I1-t04.wav": "takes/2026-11-30-intro-i1-slow/I1-t04.wav", "I2-t01.wav": "takes/2026-11-30-intro-i2/I2-t01.wav", **{p[0].split("/")[-1]: p[0] for p in json.load(open("takes/2026-12-05-promo-blurb-f/manifest.json"))["parts"]}}.get(name)
            if f is None: break
            x, _ = sf.read(f); x = x.mean(1) if x.ndim > 1 else x; a0, a1 = s["src_span"]; segs.append((s["at"], s["gain"] * np.stack([x[a0:a1]] * 2, 1)))
        else:
            st = min(a for a, _ in segs); en = max(a + len(z) for a, z in segs); Zs = np.zeros((en - st, 2))
            for a, z in segs: Zs[a - st:a - st + len(z)] += z
            lines.append({"t": r["t"], "voice": "G", "text": r["text"], "src": ", ".join(sorted({s["src"] for s in r["segments"]})), "how": "dry source matched", "ncc": min(s["ncc"] for s in r["segments"]), "gain": round(float(np.median([s["gain"] for s in r["segments"]])), 4), "at": st, "z": Zs, "narrator": True})
    for l in lines: l["lufs"] = lufs(l["z"]); l["register"] = "narrator" if l.get("narrator") else ("in scene" if l["voice"] == "G" else "")
    lines.sort(key=lambda l: l["t"])
    ref = float(np.median([l["lufs"] for l in lines if l["voice"] in "MW" and l["lufs"] > -60])); nar = [l["lufs"] for l in lines if l["register"] == "narrator"]
    tn = float(np.median(nar)) if nar else None; N = M.copy()
    for l in lines:
        if l["voice"] != "G" or l["lufs"] <= -60: l["delta_db"] = 0.0; continue
        tgt = tn if l["register"] == "narrator" else ref + OFFSET; l["target"] = round(tgt, 2); l["delta_db"] = round(tgt - l["lufs"], 2)
        a = l["at"]; k = min(len(l["z"]), len(N) - a); N[a:a + k] += (10 ** (l["delta_db"] / 20) - 1) * l["z"][:k]
    for l in lines: l["lufs_after"] = lufs(l["z"] * 10 ** (l["delta_db"] / 20)) if l["voice"] == "G" and l["lufs"] > -60 else l["lufs"]
    out = f"{O}/{ep}-regain.wav"; sf.write(out, N.astype(np.float32), sr, subtype="FLOAT")
    report[ep] = {"master": wav, "master_sha256": H(wav), "out": out, "reference_MW_median_lufs": round(ref, 2), "in_scene_target": round(ref + OFFSET, 2), "narrator_target": None if tn is None else round(tn, 2),
                  "lines": [{k: v for k, v in l.items() if k != "z"} for l in lines]}
    print(f"{ep}: Man+Woman median {ref:.1f} -> in-scene Ghost target {ref + OFFSET:.1f}; narrator target {tn}; {sum(1 for l in lines if l['voice'] == 'G')} Ghost lines, {sum(1 for l in lines if l['voice'] in 'MW')} Man/Woman lines")
json.dump({"tool": f"{O}/build/regain.py", "decision": "director 2026-12-17: two registers; in-scene Ghost at -4 LU against the Man and Woman", "offset_lu": OFFSET, "episodes": report}, open(f"{O}/regain.json", "w"), indent=1)
txt = ["Ghost re-gain, per line: ffmpeg ebur128 integrated loudness (LUFS) of each line's pre-mix stem as it sits in the master, before -> after.", ""]
for ep, R in report.items():
    txt.append(f"== {ep}  Man+Woman median {R['reference_MW_median_lufs']}  |  in-scene Ghost target {R['in_scene_target']}  |  narrator target {R['narrator_target']}")
    for l in R["lines"]:
        t = l["t"]; txt.append(f"{ep} {int(t // 60)}:{t % 60:05.2f}  {l['voice']}  {l['lufs']:6.1f} -> {l['lufs_after']:6.1f}  ({l['delta_db']:+5.1f} dB)  {l['register']:9s} {l['text'][:64]}  [{l['how']}, ncc {l['ncc']}]")
    txt.append("")
open(f"{O}/per-line.txt", "w", encoding="utf-8").write("\n".join(txt)); os.remove(f"{O}/tmp.wav")
