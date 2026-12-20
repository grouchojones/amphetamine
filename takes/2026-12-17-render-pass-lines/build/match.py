"""Render pass, decision 4, for the masters not built from scene2a.py alone (E1 trailer, E2): every dry source take is cut into
voiced segments, put through the same processing it had (scene.py: tempo, the Woman's room), found in the master by normalised
cross-correlation and fitted with a least-squares gain. Each srt line's stem = the sum of its fitted segments. E2's scene 2a comes
from the exact line stems (scene2a.py --line-stems, bit-identical). Not covered: the Man's entrance exchange (place_exchange.py).
    python takes/2026-12-17-render-pass-lines/build/match.py
"""
import json, re, subprocess, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
O = "takes/2026-12-17-render-pass-lines"; sr = 44100; D = 4
U = {k: v for k, v in json.load(open("direction/scene1-t.json", encoding="utf-8")).items() if k[0] != "_"}
U.update({k: v for k, v in json.load(open("direction/scene1-r.json", encoding="utf-8")).items() if k[0] != "_" and k not in U})
TK = {**json.load(open("casting/scene1-takes-aa.json"))["takes"], **json.load(open("casting/scene1-takes-ac.json"))["takes"]}
TK_ALT = {"S1-04": "takes/2026-11-30-scene1o-04/S1-04-t03.wav", "S1-07": "takes/2026-11-30-thanks-b/S1-07cue-t02.wav"}
TEMPO = {"S1-02": 1.1, "S1-03": 1.1, "S1-08": 1.1, "S1-09": 1.0}
rng = np.random.default_rng(1998); L = int(.55 * sr); ir = rng.standard_normal((L, 2)) * np.exp(-np.arange(L) / sr * 9)[:, None]
for d, g in ((.011, .5), (.019, .4), (.031, .3), (.047, .2)): ir[int(d * sr), 0] += g * 8; ir[int((d + .004) * sr), 1] += g * 8
ir = sosfilt(butter(2, 5200, fs=sr, output="sos"), ir, axis=0); ir *= .16 / np.sqrt((ir ** 2).sum(0))
def room(y):
    y = sosfilt(butter(1, 7500, fs=sr, output="sos"), sosfilt(butter(1, 110, "high", fs=sr, output="sos"), y))
    z = np.zeros((len(y) + L, 2)); z[:len(y)] += np.stack([y * .92, y * .62], 1); w = np.stack([fftconvolve(y, ir[:, c]) for c in (0, 1)], 1)[:len(z)]; z[:len(w)] += w * 1.6; return z
def tempo(y, f):
    if f == 1: return y
    q = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-af", f"atempo={f}", "-f", "f32le", "-"], input=y.astype("<f4").tobytes(), capture_output=True, check=True)
    return np.frombuffer(q.stdout, "<f4").astype(float)
def mono(p): x, s = sf.read(p); assert s == sr; return x.mean(1) if x.ndim > 1 else x
def segs(y, gap=.18, db=40):
    n = sr // 100; e = 20 * np.log10(np.sqrt((y[:len(y) // n * n].reshape(-1, n) ** 2).mean(1)) + 1e-9); on = e > e.max() - db; out = []; i = 0
    while i < len(on):
        if not on[i]: i += 1; continue
        j = i
        while j < len(on) and (on[j] or (j + int(gap * 100) < len(on) and on[j:j + int(gap * 100)].any())): j += 1
        if j - i >= 15: out.append((max(0, i - 3) * n, min(len(y), (j + 3) * n)))
        i = j
    return out
SRC = []   # (voice, name, processed-signal maker)
for u, v in U.items():
    for f in {TK.get(u), TK_ALT.get(u)} - {None}:
        y = mono(f); y = y if "cue" in v else tempo(y, TEMPO.get(u, 1.08 if v["voice"] == "W" else 1.0))
        SRC.append((v["voice"], f"{u}:{f.split('/')[-1]}", y, v["voice"] == "W"))
for f in [p["file"] for p in json.load(open("takes/2026-12-06-ep1-rough-b/manifest.json"))["parts"]] + ["takes/2026-11-30-intro-i1-slow/I1-t04.wav", "takes/2026-11-30-intro-i2/I2-t01.wav"] + [p[0] for p in json.load(open("takes/2026-12-05-promo-blurb-f/manifest.json"))["parts"]]:
    SRC.append(("G", f.split("/")[-1], mono(f), False))
def srt(p):
    out = []
    for b in open(p, encoding="utf-8").read().strip().split("\n\n"):
        Ls = b.strip().split("\n"); a, e = [sum(float(x) * k for x, k in zip(t.strip().replace(",", ".").split(":"), (3600, 60, 1))) for t in Ls[1].split("-->")]
        m = re.match(r"([A-Z]+):\s*(.*)", " ".join(Ls[2:])); out.append((a, e, m.group(1)[0] if m else None, m.group(2) if m else None))
    return out
def lufs(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    s = r[r.rfind("Summary:"):]; return float(re.search(r"I:\s+(-?[\d.]+|-inf)", s).group(1))
EP = {"E1": ("takes/2026-12-05-promo-k/promo.wav", "takes/2026-12-05-promo-k/transcript.srt", None),
      "E2": ("takes/2026-12-16-ep1-close-c/amphetamine-ep1-master.wav", "takes/2026-12-16-ep1-close-c/transcript.srt", "takes/2026-12-17-rp-lines-ep1-s2a-mix-m")}
res = {}
for ep, (wav, sp, s2a) in EP.items():
    M, _ = sf.read(wav); mm = M.mean(1); md = mm[::D]; e2 = np.concatenate([[0], np.cumsum(md ** 2)]); hits = []
    for voice, name, y, isroom in SRC:
        for a0, a1 in segs(y):
            z = room(y[a0:a1]) if isroom else np.stack([y[a0:a1]] * 2, 1); zm = z.mean(1); zd = zm[::D]
            c = fftconvolve(md, zd[::-1])[len(zd) - 1:len(md)]; en = np.sqrt(e2[len(zd):len(md) + 1] - e2[:len(md) - len(zd) + 1] + 1e-12)[:len(c)]
            ncc = c / (en * np.sqrt((zd ** 2).sum())); k0 = int(np.argmax(ncc)) * D
            best = max(range(max(0, k0 - 2 * D), min(len(mm) - len(zm), k0 + 2 * D) + 1), key=lambda k: float(mm[k:k + len(zm)] @ zm))
            w = M[best:best + len(z)]; g = float((w * z).sum() / (z * z).sum()); q = float((w * z).sum() / np.sqrt((w * w).sum() * (z * z).sum()))
            if q > .75 and g > 0: hits.append({"voice": voice, "src": name, "src_span": [a0, a1], "at": best, "gain": g, "ncc": round(q, 3), "z": g * z})
    keep = []   # one match per master position (a take used twice in the play is found once, where it fits best)
    for h in sorted(hits, key=lambda h: -h["ncc"]):
        if all(h["at"] + len(h["z"]) <= k["at"] or k["at"] + len(k["z"]) <= h["at"] or (min(h["at"] + len(h["z"]), k["at"] + len(k["z"])) - max(h["at"], k["at"])) < .3 * len(h["z"]) for k in keep): keep.append(h)
    lines = srt(sp); rows = []
    for li, (a, e, v, txt) in enumerate(lines):
        if v is None: continue
        mine = [h for h in keep if a - .3 <= h["at"] / sr <= e + .1]
        if s2a and not mine: continue
        if not mine: rows.append({"line": li, "t": round(a, 2), "voice": v, "text": txt, "lufs": None, "how": "not found"}); continue
        st = min(h["at"] for h in mine); en_ = max(h["at"] + len(h["z"]) for h in mine); Z = np.zeros((en_ - st, 2))
        for h in mine: Z[h["at"] - st:h["at"] - st + len(h["z"])] += h["z"]
        p = f"{O}/seg/{ep}-{li:03d}-{v}.wav"; sf.write(p, Z.astype(np.float32), sr, subtype="FLOAT")
        rows.append({"line": li, "t": round(a, 2), "voice": v, "text": txt, "lufs": lufs(p), "how": "matched: " + ", ".join(f"{h['src']} ncc {h['ncc']} gain {h['gain']:.4f}" for h in mine), "segments": [{k: h[k] for k in ("src", "src_span", "at", "gain", "ncc")} for h in mine]})
    if s2a:   # exact: scene 2a line stems, the scene found in the master as for E3/E4
        man = json.load(open(s2a + "/manifest.json", encoding="utf-8")); n = sf.info(s2a + "/scene.wav").frames; Ls = [(r, np.load(f"{s2a}/lines/{j:02d}-{r['voice']}.npy")) for j, r in enumerate(man["lines"])]
        V = np.zeros((n, 2))
        for r, z in Ls: i = r["sample"]; k = min(len(z), n - i); V[i:i + k] += z[:k]
        c = fftconvolve(mm, V.mean(1)[::-1])[n - 1:]; lag = int(np.argmax(c[:len(mm) - 1])); seg = M[lag:lag + n]; Vv = V[:len(seg)]
        g = float((seg * Vv).sum() / (Vv * Vv).sum()); print(ep, "2a at", round(lag / sr, 2), "gain", round(g, 4))
        for j, (r, z) in enumerate(Ls):
            p = f"{O}/seg/{ep}-2a-{j:02d}-{r['voice']}.wav"; sf.write(p, (g * z).astype(np.float32), sr, subtype="FLOAT")
            rows.append({"line": f"2a-{j}", "t": round((lag + r["sample"]) / sr, 2), "voice": r["voice"], "text": None, "lufs": lufs(p), "how": f"exact stem, scene 2a gain {g:.4f}", "scene_at_sample": lag, "scene_gain": g})
    rows.sort(key=lambda r: r["t"]); res[ep] = rows
    for r in rows: print(ep, f"{r['t']:7.2f}", r["voice"], r["lufs"], (r["text"] or "")[:50], "|", r["how"][:90])
json.dump(res, open(f"{O}/lines-e1e2.json", "w"), indent=1)
