"""Design candidate voices. Each brief is one request with a fixed seed; the audio is a preview, nothing is saved as a voice.
    python pipeline/design.py casting/woman-briefs.json --label woman-design-a
"""
import argparse, base64, datetime, hashlib, json, sys, urllib.error
from pathlib import Path
from generate import ROOT, API, api_key, call
ap = argparse.ArgumentParser(); ap.add_argument("briefs", type=Path); ap.add_argument("--label", required=True); a = ap.parse_args()
spec = json.loads(a.briefs.read_text(encoding="utf-8")); key = api_key()
out = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"; out.mkdir(exist_ok=False)
man = {"run": out.name, "endpoint": f"POST {API}/v1/voice-design", "line": spec["line"], "candidates": []}
for b in spec["briefs"]:
    body = {"instruction": b["instruction"], "reference_text": spec["line"], "language": "en", "n": 1, "seed": b["seed"]}
    try:
        r = json.loads(call("POST", "/v1/voice-design", key, body, {"model": "voice-design-1"}))
    except urllib.error.HTTPError as e:
        man["candidates"].append({"name": b["name"], "error": [e.code, e.read().decode("utf-8", "replace")[:400]]}); print(man["candidates"][-1]); continue
    c = r["candidates"][0]; audio = base64.b64decode(c.pop("audio_base64"))
    ext = "mp3" if audio[:3] == b"ID3" or audio[:2] == b"\xff\xfb" else "wav"
    (out / f"{b['name']}.{ext}").write_bytes(audio)
    man["candidates"].append({"name": b["name"], "file": f"{b['name']}.{ext}", "sha256": hashlib.sha256(audio).hexdigest(), "request": body, "response_fields": c, "cost_usd": 0.01})
    print(b["name"], ext, len(audio), {k: (v if not isinstance(v, str) or len(v) < 60 else v[:40] + "...") for k, v in c.items()})
(out / "manifest.json").write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
