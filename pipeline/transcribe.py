"""Word-check takes with Fish ASR; writes asr.json beside each manifest.
    python pipeline/transcribe.py takes/<run> [...]
"""
import json, sys
from pathlib import Path
import requests
from generate import API, api_key, asr_bytes
key = api_key()
for d in map(Path, sys.argv[1:]):
    out = {"endpoint": f"POST {API}/v1/asr", "model": "transcribe-1-pro",
           "params": {"language": "en", "ignore_timestamps": "false", "diarize": "false"}, "results": {}}
    for p in sorted(x for x in d.glob("*.wav") if not x.name.startswith("stem-")):  # stems cost money and tell us nothing
        r = requests.post(f"{API}/v1/asr", data=out["params"], timeout=180,
                          headers={"Authorization": f"Bearer {key}", "model": out["model"],
                                   "User-Agent": "python-client"},
                          files={"audio": (p.name, asr_bytes(p), "audio/wav")})
        if r.status_code != 200:
            sys.exit(f"{p.name}: {r.status_code} {r.text[:300]}")
        out["results"][p.name] = r.json()
        print(p.name, r.json()["text"])
    (d / "asr.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
