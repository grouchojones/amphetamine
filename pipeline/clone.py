"""Create a private Fish voice from the segment recorded in a casting/*.json file,
and write the voice id back to it.

    python pipeline/clone.py casting/TWB_Prelude-reference.json --title ghost-ref-a
"""
import argparse, datetime, hashlib, json, sys
from pathlib import Path
import requests
from generate import API, ROOT, api_key, wallet

ap = argparse.ArgumentParser()
ap.add_argument("record", type=Path)
ap.add_argument("--title", required=True)
a = ap.parse_args()
rec = json.loads(a.record.read_text(encoding="utf-8"))
if rec.get("voice"):
    sys.exit(f"already cloned: {rec['voice']['id']}")
seg = ROOT / "casting" / "reference" / rec["dry_segment"]["file"]
audio = seg.read_bytes()
if hashlib.sha256(audio).hexdigest() != rec["dry_segment"]["sha256"]:
    sys.exit("segment does not match its recorded hash")
key = api_key()
params = {"type": "tts", "title": a.title, "train_mode": "fast",
          "visibility": "private", "enhance_audio_quality": "false"}
before = wallet(key)
r = requests.post(f"{API}/model", data=params, timeout=180,
                  headers={"Authorization": f"Bearer {key}", "User-Agent": "python-client"},
                  files={"voices": ("reference.wav", audio, "audio/wav")})
if r.status_code != 201:
    sys.exit(f"clone failed: {r.status_code} {r.text[:500]}")
m = r.json()
rec["status"] = "cloned"
rec["speaker"] = "the director (confirmed by the director)"
rec["open"] = ["dry stem being sought; 53.4 s accepted for now"]
rec["voice"] = {"id": m["_id"], "title": m["title"], "state": m["state"],
                "visibility": m["visibility"], "request": params, "endpoint": f"POST {API}/model",
                "asr_text": [s.get("text") for s in m.get("samples") or []],
                "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "wallet_before": before, "wallet_after": wallet(key)}
a.record.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps(rec["voice"], indent=2, ensure_ascii=False))
