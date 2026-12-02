"""Background voices in the street: a multi-speaker request cloned zero-shot from the design previews of voices that
were NOT cast, so passers-by never sound like the cast. Sent as msgpack, because reference audio is binary.
    python pipeline/walla.py direction/walla-a.json ARG --label walla-arg --takes 3
The lines are sound design, heard far off through a window, not script text.
"""
import argparse, datetime, hashlib, json, sys
from pathlib import Path
import msgpack, requests
from generate import API, MODEL, PROMO_ENDS, PROMO_USD_PER_MB, ROOT, USD_PER_MB, api_key, wallet
ap = argparse.ArgumentParser(); ap.add_argument("spec", type=Path); ap.add_argument("unit"); ap.add_argument("--label", required=True); ap.add_argument("--takes", type=int, default=3)
a = ap.parse_args(); S = json.loads(a.spec.read_text(encoding="utf-8")); u = S[a.unit]
design = {}
for run in ("takes/2026-11-30-man-design-a", "takes/2026-11-30-woman-design-a"):
    m = json.loads((ROOT / run / "manifest.json").read_text(encoding="utf-8"))
    for c in m["candidates"]: design[c["name"]] = (ROOT / run / c["file"], m["line"])
refs = [[{"audio": design[v][0].read_bytes(), "text": design[v][1]}] for v in u["voices"]]
text = "".join(f"<|speaker:{i}|>{t}" for i, t in u["turns"])
body = {"text": text, "references": refs, "temperature": 0.8, "top_p": 0.8,
        "repetition_penalty": 1.2, "chunk_length": 300, "normalize": True, "latency": "normal", "format": "wav", "sample_rate": 44100,
        "prosody": {"speed": 1.0, "volume": 0, "normalize_loudness": False}}
key = api_key(); out = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"; out.mkdir(exist_ok=False)
rate = PROMO_USD_PER_MB if datetime.datetime.now(datetime.timezone.utc) < PROMO_ENDS else USD_PER_MB
man = {"run": out.name, "tool": "pipeline/walla.py", "endpoint": f"POST {API}/v1/tts", "spec": a.spec.as_posix(), "spec_sha256": hashlib.sha256(a.spec.read_bytes()).hexdigest(),
       "unit": a.unit, "turns": u["turns"], "voices": {v: {"file": design[v][0].relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(design[v][0].read_bytes()).hexdigest()} for v in u["voices"]},
       "model": MODEL, "request_body": {k: v for k, v in body.items() if k != "references"}, "note": "references sent as msgpack binary; no seed", "wallet_before": wallet(key), "takes": []}
save = lambda: (out / "manifest.json").write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
for n in range(1, a.takes + 1):
    r = requests.post(f"{API}/v1/tts", data=msgpack.packb(body), timeout=180,
                      headers={"Authorization": f"Bearer {key}", "Content-Type": "application/msgpack", "model": MODEL, "User-Agent": "python-client"})
    row = {"take": n, "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat()}; man["takes"].append(row)
    if r.status_code != 200: row["error"] = [r.status_code, r.text[:400]]; save(); sys.exit(str(row["error"]))
    name = f"{a.unit}-t{n:02d}.wav"; (out / name).write_bytes(r.content); size = len(text.encode("utf-8"))
    row.update(file=name, sha256=hashlib.sha256(r.content).hexdigest(), input_bytes=size, cost_usd_estimated=round(size * rate / 1e6, 6)); save(); print(out.name, name, len(r.content))
man["wallet_after"] = wallet(key); save()
