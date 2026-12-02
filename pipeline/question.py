"""Measure the Man's turns in exchange takes: does a line end rising (a question), and how emphatic is it (loudness, pitch range)?
    python pipeline/question.py takes/<run> [...]    turns from who-voice.json; word times from who.json ASR
"""
import json, re, sys
from pathlib import Path
import numpy as np, soundfile as sf
sr = 44100
def f0track(x):
    out = []
    for i in range(0, len(x) - 2048, 441):
        w = x[i:i+2048] - x[i:i+2048].mean()
        if np.sqrt((w ** 2).mean()) < .015: out.append(np.nan); continue
        r = np.fft.irfft(np.abs(np.fft.rfft(w * np.hanning(2048), 4096)) ** 2)[:2048]; p = sr // 400 + int(np.argmax(r[sr//400:sr//60]))
        out.append(sr / p if r[p] > .45 * r[0] else np.nan)
    return np.array(out)
def act(y): e = np.sqrt((y[:len(y)//441*441].reshape(-1, 441) ** 2).mean(1)); return 20 * np.log10(np.sqrt((e[e > .2 * np.percentile(e, 95)] ** 2).mean()))
W = lambda s: re.sub(r"[^a-z' ]+", " ", s.lower()).split()
for d in map(Path, sys.argv[1:]):
    who = json.loads((d / "who.json").read_text(encoding="utf-8")); tv = json.loads((d / "who-voice.json").read_text(encoding="utf-8"))
    for f, turns in tv.items():
        x, _ = sf.read(d / f); x = x if x.ndim == 1 else x.mean(1); words = [(w, s) for s in who[f]["asr"]["segments"] for w in W(s["text"])]
        whole = act(x); res = []
        for r in turns:
            if r["want"] != "M": continue
            t0, t1 = r["t"]; y = x[int(t0 * sr):int(t1 * sr)]; tr = f0track(y); ok = tr[~np.isnan(tr)]
            ends = [s["end"] for w, s in words if t0 - .05 <= s["start"] and s["end"] <= t1 + .05 and w in ("it", "electricity", "glory")]
            rises = []
            for e in ends:   # last voiced 0.3 s of the word against the 0.3 s before it, semitones
                a, b = int((e - t0 - .3) * 100), int((e - t0) * 100); c = int((e - t0 - .6) * 100)
                late, early = tr[max(a, 0):b], tr[max(c, 0):max(a, 0)]
                late, early = late[~np.isnan(late)], early[~np.isnan(early)]
                rises.append(round(float(12 * np.log2(np.median(late) / np.median(early))), 1) if len(late) > 2 and len(early) > 2 else None)
            res.append({"t": [t0, t1], "rel_db": round(float(act(y) - whole), 1), "abs_db": round(float(act(y)), 1), "f0_med": round(float(np.median(ok))) if len(ok) else None,
                        "range_st": round(float(12 * np.log2(np.percentile(ok, 90) / np.percentile(ok, 10))), 1) if len(ok) > 4 else None, "end_rise_st": rises})
        print(d.name, f, res)
