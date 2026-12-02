"""Generate a passage in multi-speaker mode, so each line is performed off the one before it.
    python pipeline/dialogue.py direction/man-dialogue-a.json E --cast M=casting/man.json W=casting/woman.json --label man-dlg-m3-e --takes 2
"""
import argparse, datetime, hashlib, json, re, sys, urllib.error
from pathlib import Path
from generate import API, MODEL, PROMO_ENDS, PROMO_USD_PER_MB, ROOT, USD_PER_MB, api_key, call, wallet
ap = argparse.ArgumentParser(); ap.add_argument("passages", type=Path); ap.add_argument("unit")
ap.add_argument("--cast", nargs="+", required=True); ap.add_argument("--label", required=True); ap.add_argument("--takes", type=int, default=2); ap.add_argument("--script", default="script/Amphetamine v4.txt", help="text the turns are checked against")
a = ap.parse_args()
norm = lambda s: " ".join(re.sub(r"[^a-z0-9']+", " ", s.replace("’", "'").lower()).split())
script = norm((ROOT / a.script).read_text(encoding="utf-8"))
turns = json.loads(a.passages.read_text(encoding="utf-8"))[a.unit]
for _, t in turns:
    for s in re.split(r"(?<=[.!?:])\s+", re.sub(r"\[[^\]]*\]|</?[a-z]+>", " ", t)):
        if norm(s.replace("guvv", "guv")) not in script:
            sys.exit(f"not in script: {s!r}")
cast = {k: json.loads(Path(v).read_text(encoding="utf-8"))["voice"] for k, v in (c.split("=") for c in a.cast)}
order = list(cast)
sent = "".join(f"<|speaker:{order.index(w)}|>{t}" for w, t in turns)
body = {"text": sent, "reference_id": [cast[k]["id"] for k in order], "temperature": 0.7, "top_p": 0.7, "repetition_penalty": 1.2,
        "chunk_length": 300, "condition_on_previous_chunks": True, "normalize": True, "latency": "normal",
        "format": "wav", "sample_rate": 44100, "prosody": {"speed": 1.0, "volume": 0, "normalize_loudness": False}}
key = api_key()
out = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"; out.mkdir(exist_ok=False)
rate = PROMO_USD_PER_MB if datetime.datetime.now(datetime.timezone.utc) < PROMO_ENDS else USD_PER_MB
man = {"run": out.name, "tool": "pipeline/dialogue.py", "endpoint": f"POST {API}/v1/tts", "passages": a.passages.as_posix(),
       "passages_sha256": hashlib.sha256(a.passages.read_bytes()).hexdigest(), "script": a.script, "script_sha256": hashlib.sha256((ROOT / a.script).read_bytes()).hexdigest(), "unit": a.unit, "turns": turns,
       "cast": {k: {"id": v["id"], "title": v["title"]} for k, v in cast.items()}, "model": MODEL,
       "request_headers": {"model": MODEL}, "request_body": body,
       "note": "No seed: rerunning reproduces the request, not the samples.", "wallet_before": wallet(key), "takes": []}
save = lambda: (out / "manifest.json").write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
for n in range(1, a.takes + 1):
    row = {"take": n, "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat()}; man["takes"].append(row)
    try:
        audio = call("POST", "/v1/tts", key, body, {"model": MODEL})
    except urllib.error.HTTPError as e:
        row["error"] = {"status": e.code, "body": e.read().decode("utf-8", "replace")[:500]}; save(); sys.exit(str(row["error"]))
    size = len(sent.encode("utf-8")); name = f"{a.unit}-t{n:02d}.wav"; (out / name).write_bytes(audio)
    row.update(file=name, sha256=hashlib.sha256(audio).hexdigest(), input_bytes=size,
               cost_usd_estimated=round(size * rate / 1e6, 6), usd_per_million_bytes=rate)
    save(); print(out.name, name, len(audio))
man["wallet_after"] = wallet(key); save()
