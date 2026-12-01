"""Word-check dialogue takes, measure them, and join take 1 and 2 of each voice into one listening reel.
    python pipeline/man_compare.py --date 2026-12-01 --label man-compare-a
Reel: raw takes with silence between; no gain or processing.
"""
import argparse, difflib, hashlib, json, re
from pathlib import Path
import numpy as np, soundfile as sf
ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser(); ap.add_argument("--date", required=True); ap.add_argument("--label", required=True); a = ap.parse_args()
W = lambda s: re.sub(r"[^a-z0-9' ]+", " ", re.sub(r"\[[^\]]*\]", " ", s).replace("’", "'").lower().replace("guvv", "guv").replace("luv", "love").replace("okay", "ok")).split()
sr = 44100; parts, rows, t = [], [], 0.0
def f0(x):
    out = []
    for i in range(0, len(x) - 2048, 1024):
        w = x[i:i+2048] - x[i:i+2048].mean()
        if np.sqrt((w**2).mean()) < .02: continue
        r = np.fft.irfft(np.abs(np.fft.rfft(w * np.hanning(2048), 4096))**2)[:2048]; lo, hi = sr // 400, sr // 65
        k = lo + int(np.argmax(r[lo:hi])); 
        if r[k] > .5 * r[0]: out.append(sr / k)
    return np.array(out)
for v in ("m3", "t1", "t2", "t3", "t4"):
    for u in ("E", "N"):
        d = ROOT / "takes" / f"{a.date}-man-dlg-{v}-{u.lower()}"; man = json.loads((d / "manifest.json").read_text(encoding="utf-8")); asr = json.loads((d / "asr.json").read_text(encoding="utf-8"))
        want = W(" ".join(x[1] for x in man["turns"]))
        for k in man["takes"]:
            x, s = sf.read(d / k["file"]); assert s == sr; x = x if x.ndim == 1 else x.mean(1)
            got = W(asr["results"][k["file"]]["text"]); diff = [(" ".join(want[i:j]), " ".join(got[m:n])) for o, i, j, m, n in difflib.SequenceMatcher(None, want, got, False).get_opcodes() if o != "equal"]
            p = f0(x); st = 12 * np.log2(np.percentile(p, [10, 90]) / np.median(p))
            rows.append({"voice": v, "passage": u, "file": f"{d.name}/{k['file']}", "sha256": k["sha256"], "starts_at": f"{int(t//60)}:{t%60:04.1f}", "dur_s": round(len(x)/sr, 1), "f0_median": round(float(np.median(p))), "f0_range_st": round(float(st[1]-st[0]), 1), "word_diffs": diff})
            print(rows[-1]); parts += [x, np.zeros(int(1.5 * sr))]; t += len(x) / sr + 1.5
out = ROOT / "takes" / f"{a.date}-{a.label}"; out.mkdir(exist_ok=False); y = np.concatenate(parts)
sf.write(out / "reel.wav", y, sr, subtype="PCM_16")
(out / "manifest.json").write_text(json.dumps({"run": out.name, "tool": "pipeline/man_compare.py", "tool_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "processing": "none; 1.5 s between takes", "rows": rows}, indent=2) + "\n", encoding="utf-8")
