"""Pick, for each Ghost line, the take nearest a reference take in voicing, pitch and brightness, and give the level
(active RMS before the final gain) that puts it at the reference's loudness (LUFS). Rewrites the G rows of a cue file.
    python pipeline/pick_like.py direction/scene2a-cues.json --ref takes/.../S2-06-t01.wav --ref-level -23 --glob "takes/2026-12-02-s2a-*/S2-{u}-t0*.wav"
"""
import argparse, glob, json
from pathlib import Path
import numpy as np, pyloudnorm as pl, soundfile as sf
sr = 44100; meter = pl.Meter(sr, block_size=0.2)
def trim(x):
    n = sr // 100; e = 20 * np.log10(np.sqrt((x[:len(x)//n*n].reshape(-1, n) ** 2).mean(1)) + 1e-9); k = np.where(e > np.percentile(e, 95) - 45)[0]; return x[max(0, k[0] - 2) * n:(k[-1] + 6) * n]
def act(y): e = np.sqrt((y[:len(y)//441*441].reshape(-1, 441) ** 2).mean(1)); return 20 * np.log10(np.sqrt((e[e > .2 * np.percentile(e, 95)] ** 2).mean()))
def feat(f):
    x, _ = sf.read(f); x = trim(x if x.ndim == 1 else x.mean(1)); fr = [x[i:i+2048] for i in range(0, len(x) - 2048, 512)]; v = k = 0; f0 = []
    e = np.array([np.sqrt((w ** 2).mean()) for w in fr])
    for w, on in zip(fr, e > .1 * e.max()):
        if not on: continue
        w = w - w.mean(); r = np.fft.irfft(np.abs(np.fft.rfft(w * np.hanning(2048), 4096)) ** 2)[:2048]; p = sr // 500 + int(np.argmax(r[sr//500:sr//65])); k += 1
        if r[p] > .5 * r[0]: v += 1; f0.append(sr / p)
    S = np.abs(np.fft.rfft(x)) ** 2; q = np.fft.rfftfreq(len(x), 1 / sr); tilt = 10 * np.log10(S[(q > 1000) & (q < 5000)].sum() / S[(q > 80) & (q < 1000)].sum())
    return dict(v=v / k, f0=float(np.median(f0)) if f0 else 0.0, tilt=float(tilt), lufs=float(meter.integrated_loudness(np.concatenate([x, np.zeros(sr // 2)]))), act=float(act(x)))
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cues"); ap.add_argument("--ref", required=True); ap.add_argument("--ref-level", type=float, default=-23.0); ap.add_argument("--glob", required=True); a = ap.parse_args()
    R = feat(a.ref); level = lambda F: round(a.ref_level + (R["lufs"] - R["act"]) - (F["lufs"] - F["act"]), 1)
    dist = lambda F: abs(F["v"] - R["v"]) / .1 + abs(12 * np.log2(max(F["f0"], 50) / R["f0"])) / 1.5 + abs(F["tilt"] - R["tilt"]) / 2
    C = json.loads(Path(a.cues).read_text(encoding="utf-8")); ref = Path(a.ref).as_posix(); report = {}
    for c in C["cues"]:
        if c[0] != "G" or "/S2-0" not in c[1].replace("\\", "/") or "L-t" in c[1]: continue
        u = c[1].replace("\\", "/").split("/S2-")[1][:2]
        if ref.endswith(f"/S2-{u}-t01.wav") or Path(c[1]).as_posix() == ref: c[1] = ref; c[3:] = [a.ref_level]; continue
        rows = sorted((dist(feat(f)), Path(f).as_posix()) for f in glob.glob(a.glob.format(u=u)))
        F = feat(rows[0][1]); c[1] = rows[0][1]; c[3:] = [level(F)]
        report[u] = {"pick": rows[0][1], "distance": round(rows[0][0], 2), "next": [[round(d, 2), f] for d, f in rows[1:3]], "voicing": round(F["v"], 2), "f0": round(F["f0"]), "tilt_db": round(F["tilt"], 1), "level": c[3]}
    C["ghost_picks"] = {"ref": ref, "ref_features": {k: round(v, 2) for k, v in R.items()}, "picks": report}
    Path(a.cues).write_text(json.dumps(C, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for u, r in report.items(): print(u, r["distance"], r["pick"].split("/")[-2:], r["voicing"], r["f0"], r["tilt_db"], r["level"], [n[0] for n in r["next"]])
    print("ref", {k: round(v, 2) for k, v in R.items()})


if __name__ == "__main__":
    main()
