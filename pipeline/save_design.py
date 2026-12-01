"""Save one designed candidate as a private Fish voice; records the id in a casting file.
    python pipeline/save_design.py takes/<design run> W2-street-leaning --title woman-w2 --record casting/woman.json
"""
import argparse, datetime, hashlib, json, sys
from pathlib import Path
import requests
from generate import API, ROOT, api_key, wallet
ap = argparse.ArgumentParser(); ap.add_argument("run", type=Path); ap.add_argument("name")
ap.add_argument("--title", required=True); ap.add_argument("--role", default="The Woman"); ap.add_argument("--record", type=Path, required=True); ap.add_argument("--status", default="director's choice"); a = ap.parse_args()
if a.record.exists(): sys.exit(f"{a.record} exists")
man = json.loads((a.run / "manifest.json").read_text(encoding="utf-8"))
c = next(x for x in man["candidates"] if x["name"] == a.name)
audio = (a.run / c["file"]).read_bytes()
if hashlib.sha256(audio).hexdigest() != c["sha256"]: sys.exit("audio does not match manifest")
key = api_key(); before = wallet(key)
data = [("type", "tts"), ("title", a.title), ("train_mode", "fast"), ("visibility", "private"), ("enhance_audio_quality", "false"),
        ("texts", man["line"]), ("voice_design_signatures", c["response_fields"]["signature"])]
r = requests.post(f"{API}/model", data=data, files={"voices": ("w.wav", audio, "audio/wav")}, timeout=180,
                  headers={"Authorization": f"Bearer {key}", "User-Agent": "python-client"})
if r.status_code != 201: sys.exit(f"{r.status_code} {r.text[:400]}")
m = r.json()
rec = {"role": a.role, "status": a.status, "design": {"run": man["run"], "candidate": a.name, "seed": c["request"]["seed"], "audio_sha256": c["sha256"]},
       "voice": {"id": m["_id"], "title": m["title"], "state": m["state"], "visibility": m["visibility"], "request": [d for d in data if d[0] != "voice_design_signatures"] + [("voice_design_signatures", "see design manifest")],
                 "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "wallet_before": before, "wallet_after": wallet(key)}}
a.record.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps(rec["voice"], indent=2))
