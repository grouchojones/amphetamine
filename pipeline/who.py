"""Which voice spoke each turn of a multi-speaker take: pitch per turn, and Fish ASR diarization.
    python pipeline/who.py takes/<run> [...]      writes who.json beside each manifest
"""
import json, re, sys
from pathlib import Path
import numpy as np, requests, soundfile as sf
from generate import API, api_key, asr_bytes
key = api_key(); W = lambda s: re.sub(r"[^a-z' ]+", " ", re.sub(r"\[[^\]]*\]", " ", s).replace("’", "'").lower()).split()
def f0(x, sr):
    o = []
    for i in range(0, len(x) - 2048, 441):
        w = x[i:i+2048] - x[i:i+2048].mean()
        if np.sqrt((w**2).mean()) < .02: continue
        r = np.fft.irfft(np.abs(np.fft.rfft(w * np.hanning(2048), 4096))**2)[:2048]; lo, hi = sr // 500, sr // 65; k = lo + int(np.argmax(r[lo:hi]))
        if r[k] > .5 * r[0]: o.append(sr / k)
    return round(float(np.median(o))) if o else None
for d in map(Path, sys.argv[1:]):
    man = json.loads((d / "manifest.json").read_text(encoding="utf-8")); res = {}
    for k in man["takes"]:
        p = d / k["file"]; x, sr = sf.read(p); x = x if x.ndim == 1 else x.mean(1)
        r = requests.post(f"{API}/v1/asr", data={"language": "en", "ignore_timestamps": "false", "diarize": "true"}, timeout=180, headers={"Authorization": f"Bearer {key}", "model": "transcribe-1-pro", "User-Agent": "python-client"}, files={"audio": (p.name, asr_bytes(p), "audio/wav")})
        if r.status_code != 200: sys.exit(f"{r.status_code} {r.text[:300]}")
        j = r.json(); segs = [s for s in j["segments"] if W(s["text"])]; res[p.name] = {"asr": j, "turns": []}
        print(p.name, list(segs[0])); w = [(q, s) for s in segs for q in W(s["text"])]; c = 0
        for who, t in man["turns"]:
            m = len(W(t)); S = [s for _, s in w[c:c+m]]; c += m
            if not S: continue
            row = {"want": who, "text": t.split("] ", 1)[-1][:28], "speakers_heard": sorted({str(s.get("speaker", s.get("speaker_id"))) for s in S}), "f0": f0(x[int(S[0]["start"]*sr):int(S[-1]["end"]*sr)], sr)}
            res[p.name]["turns"].append(row); print("  ", row)
    (d / "who.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
