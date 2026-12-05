"""Fish voice ids are kept out of the repo. Tracked files name a voice as <fish-voice:NAME>; the real ids live in
casting/voices.local.json (gitignored: {"man-t4": "<32-hex id>", ...}). The API call resolves names at send time
(generate.call), so manifests record the name, never the id.

    resolve("<fish-voice:man-t4>") / resolve("man-t4") -> the id      token(id or name) -> "<fish-voice:man-t4>"
"""
import json, re
from pathlib import Path

LOCAL = Path(__file__).resolve().parent.parent / "casting" / "voices.local.json"
TOK = re.compile(r"<fish-voice:([A-Za-z0-9_-]+)>")


def ids():
    return json.loads(LOCAL.read_text(encoding="utf-8")) if LOCAL.exists() else {}


def resolve(v):
    m = TOK.fullmatch(v.strip()) if isinstance(v, str) else None
    name = m.group(1) if m else v
    I = ids()
    if name in I: return I[name]
    if m: raise SystemExit(f"voice {v} is not in {LOCAL.name}: add its id there")
    return v


def token(v):
    I = ids(); rev = {i: n for n, i in I.items()}
    if v in rev: return f"<fish-voice:{rev[v]}>"
    if v in I: return f"<fish-voice:{v}>"
    return v


def redact(text):
    for n, i in ids().items(): text = text.replace(i, f"<fish-voice:{n}>")
    return text
