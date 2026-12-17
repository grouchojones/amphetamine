"""Generate takes of one unit.  Text and direction are read verbatim from the
direction script; nothing is retyped here.  Standard library only.

    python pipeline/generate.py B1 --voice <id> --voice-name Adrian --label hello-world-b1
"""
import argparse, datetime, hashlib, json, re, sys, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "direction" / "ghost-soliloquy-direction-v1.md"
API = "https://api.fish.audio"
MODEL = "drama-3"  # a misspelled model header silently falls back to s2.1-pro
USD_PER_MB = 50.0  # list price, docs 2026-11-29
PROMO_USD_PER_MB = 10.0
PROMO_ENDS = datetime.datetime(2026, 12, 15, 8, tzinfo=datetime.timezone.utc)


def asr_bytes(p):
    """The upload for Fish ASR: a 16 kHz mono WAV made in memory (the audio on disk is untouched).
    From 2026-12-04 the service answered 502 to uploads of about 4 MB and over (44.1 kHz takes past ~45 s); 16 kHz keeps a minute near 1.9 MB.
    Timestamps come back in seconds, so nothing downstream changes."""
    import io, soundfile as sf
    from scipy.signal import resample_poly
    x, sr = sf.read(p); x = x if x.ndim == 1 else x.mean(1)
    if sr != 16000: x = resample_poly(x, 16000, sr)
    b = io.BytesIO(); sf.write(b, x, 16000, subtype="PCM_16", format="WAV"); return b.getvalue()


def api_key():
    for line in (ROOT / ".env").read_text(encoding="utf-8-sig").splitlines():
        name, _, value = line.partition("=")
        if name.strip() == "FISH_API_KEY":
            return value.strip().strip("\"'")
    sys.exit("FISH_API_KEY missing from .env")


def unit(uid):
    m = re.search(rf"^### {uid}\nText: (.+)\nDirection: (.+)$",
                  SCRIPT.read_text(encoding="utf-8"), re.M)
    if not m:
        sys.exit(f"unit {uid} not found in {SCRIPT.name}")
    return m[1].strip(), m[2].strip()


def call(method, path, key, body=None, headers=None):
    if body and "reference_id" in body:          # voice names -> ids only here, at send time (pipeline/voices.py)
        from voices import resolve
        r = body["reference_id"]; body = {**body, "reference_id": [resolve(x) for x in r] if isinstance(r, list) else resolve(r)}
    req = urllib.request.Request(
        API + path, method=method,
        data=None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                 "User-Agent": "python-client", **(headers or {})})
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read()


def wallet(key):
    credit = json.loads(call("GET", "/wallet/self/api-credit", key)).get("credit")
    package = json.loads(call("GET", "/wallet/self/package", key)).get("balance")
    return {"api_credit": credit, "package_balance": package}


def intro_text(text, a):
    body = f"<slow>{text}</slow>" if a.slow else text
    return f"[{a.note}] {body}" if a.note else body


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("unit")
    ap.add_argument("--voice", required=True, help="a voice name from casting/voices.local.json (or its <fish-voice:name> token)")
    ap.add_argument("--voice-name", default=None)
    ap.add_argument("--label", required=True)
    ap.add_argument("--tags", action="store_true", help="use direction/tagged-units.json")
    ap.add_argument("--intro", action="store_true", help="undirected text from direction/intro.json")
    ap.add_argument("--note", help="with --intro: the director's words, sent as the leading [direction]")
    ap.add_argument("--slow", action="store_true", help="with --intro: wrap the text in <slow>")
    ap.add_argument("--units", help="JSON file of {id: {text, direction}} in place of the direction script")
    ap.add_argument("--cue", help="send this text verbatim: a sound cue, not script text")
    ap.add_argument("--takes", type=int, default=1)
    ap.add_argument("--max-tokens", type=int, default=None, help="max_new_tokens; the API default (1024) cuts takes off at about 47 s. Left out, nothing is sent")
    a = ap.parse_args()
    from voices import token
    a.voice = token(a.voice)                       # recorded as <fish-voice:name>; resolved to the id in call()

    key = api_key()
    if a.units:
        u = json.loads((ROOT / a.units).read_text(encoding="utf-8"))[a.unit]
        text, direction = u["text"], u["direction"]
        if "tagged" in u:
            if re.sub(r"\[[^\]]*\]|</?[a-z]+>", "", u["tagged"]).split() != text.split():
                sys.exit(f"tagged {a.unit} changes the text")
    elif a.intro:
        text, direction = json.loads((ROOT / "direction" / "intro.json").read_text(encoding="utf-8"))[a.unit], a.note or ""
    else:
        text, direction = ("", "") if a.cue else unit(a.unit)
    tagged = text
    if a.tags:
        tagged = json.loads((ROOT / "direction" / "tagged-units.json").read_text(encoding="utf-8"))[a.unit]
        bare = re.sub(r"\[[^\]]*\]|</?[a-z]+>", "", tagged).strip()
        if bare != text:
            sys.exit(f"tagged {a.unit} changes the script text: {bare!r}")
    sent = a.cue or (f"[{direction}] {u.get('tagged', text)}" if a.units else None) or (intro_text(text, a) if a.intro else f"[{direction}] {tagged}")
    now = datetime.datetime.now(datetime.timezone.utc)
    rate = PROMO_USD_PER_MB if now < PROMO_ENDS else USD_PER_MB
    body = {
        "text": sent, "reference_id": a.voice,
        "temperature": 0.7, "top_p": 0.7, "repetition_penalty": 1.2,
        "chunk_length": 300, "normalize": True, "latency": "normal",
        "format": "wav", "sample_rate": 44100,
        "prosody": {"speed": 1.0, "volume": 0, "normalize_loudness": False},
    }
    if a.max_tokens: body["max_new_tokens"] = a.max_tokens
    out = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"
    out.mkdir(parents=True, exist_ok=False)
    manifest = {
        "run": out.name, "endpoint": f"POST {API}/v1/tts",
        "direction_script_sha256": hashlib.sha256(SCRIPT.read_bytes()).hexdigest(),
        "note": "The API exposes no seed: rerunning reproduces the request, not the samples.",
        "wallet_before": wallet(key), "takes": [],
    }
    path = out / "manifest.json"
    save = lambda: path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                                   encoding="utf-8")
    for n in range(1, a.takes + 1):
        take = {
            "take": n, "unit": a.unit, "text": text, "direction": direction,
            "model": MODEL, "voice_id": a.voice, "voice_name": a.voice_name,
            "request_headers": {"model": MODEL}, "request_body": body,
            "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }
        manifest["takes"].append(take)
        try:
            audio = call("POST", "/v1/tts", key, body, {"model": MODEL})
        except urllib.error.HTTPError as e:
            take["error"] = {"status": e.code, "body": e.read().decode("utf-8", "replace")[:500]}
            save()
            sys.exit(f"take {n} failed: {take['error']}")
        name = f"{a.unit}-t{n:02d}.wav"
        (out / name).write_bytes(audio)
        size = len(sent.encode("utf-8"))
        take.update(file=name, sha256=hashlib.sha256(audio).hexdigest(), input_bytes=size,
                    cost_usd_estimated=round(size * rate / 1e6, 6), usd_per_million_bytes=rate)
        save()
        print(out / name)
    manifest["wallet_after"] = wallet(key)
    save()


if __name__ == "__main__":
    main()
