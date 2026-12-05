"""Archive Claude Code session transcripts for this project into sessions/, redacted.

  python pipeline/archive_sessions.py --all     copy every transcript (main and subagent .jsonl) now
  python pipeline/archive_sessions.py --hook    SessionEnd hook: reads the hook's JSON on stdin, copies that session
  python pipeline/archive_sessions.py --check   sweep sessions/ for anything that should not be pushed; exit 1 if found

Copies are redacted as they are written, so sessions/ never holds a raw value:
  - every value in .env (the Fish API key), never printed
  - Fish voice ids (any 32-hex id); the cast's ids are named, e.g. <fish-voice:woman-w2>
  - common credential shapes: GitHub tokens, Bearer tokens, sk- keys, AWS keys, private key blocks
  - the director's email address
The originals stay in ~/.claude/projects/ (cleanupPeriodDays keeps them).
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = Path.home() / ".claude" / "projects" / "C--Dev-amphetamine"
DST = ROOT / "sessions"

sys.path.insert(0, str(Path(__file__).parent))
from voices import ids  # noqa: E402  (the cast's ids live in casting/voices.local.json, gitignored)
NAMES = {i: n for n, i in ids().items()}
HEX32 = re.compile(r"(?<![0-9a-fA-F])[0-9a-f]{32}(?![0-9a-fA-F])")
PATTERNS = [
    (re.compile(r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}"), "<github-token>"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{40,}"), "<github-token>"),
    (re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}"), "<api-key>"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "<aws-key>"),
    (re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._\-]{20,}"), r"\1<token>"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S), "<private-key>"),
    (re.compile(r"https://[^/\s:@]+:[^/\s@]+@github\.com"), "https://<credentials>@github.com"),
]
EMAILS = ["6.jones@protonmail.com"]


def env_values():
    p = ROOT / ".env"
    if not p.exists():
        return []
    vals = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            v = line.split("=", 1)[1].strip().strip('"').strip("'")
            if len(v) >= 8:
                vals.append(v)
    return vals


def redact(text, secrets):
    for v in secrets:
        text = text.replace(v, "<redacted:.env>")
    for e in EMAILS:
        text = text.replace(e, "<director-email>")
    for rx, rep in PATTERNS:
        text = rx.sub(rep, text)
    return HEX32.sub(lambda m: "<fish-voice:%s>" % NAMES[m.group(0)] if m.group(0) in NAMES else "<hex32>", text)


def copy(src, secrets):
    out = DST / src.relative_to(SRC)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(redact(src.read_text(encoding="utf-8", errors="replace"), secrets), encoding="utf-8", newline="")
    return out


def session_files(sid):
    main = SRC / f"{sid}.jsonl"
    return ([main] if main.exists() else []) + sorted((SRC / sid).rglob("*.jsonl")) if (SRC / sid).is_dir() else ([main] if main.exists() else [])


def check():
    secrets = env_values(); bad = 0
    for f in sorted(DST.rglob("*")):
        if not f.is_file():
            continue
        t = f.read_text(encoding="utf-8", errors="replace")
        hits = sum(t.count(v) for v in secrets) + sum(t.count(e) for e in EMAILS) + len(HEX32.findall(t)) + sum(len(rx.findall(t)) for rx, _ in PATTERNS)
        if hits:
            bad += 1; print("FOUND", hits, f.relative_to(ROOT))
    print("sessions/ clean" if not bad else f"{bad} file(s) need redaction")
    return 1 if bad else 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "--all"
    if mode == "--check":
        sys.exit(check())
    secrets = env_values()
    if mode == "--hook":
        h = json.load(sys.stdin)
        tp = h.get("transcript_path", "").replace("\\", "/")
        if "/C--Dev-amphetamine/" not in tp:          # another project's session: nothing to do
            return
        files = session_files(tp.rsplit("/", 1)[-1].removesuffix(".jsonl"))
    else:
        files = sorted(SRC.rglob("*.jsonl"))
    for f in files:
        copy(f, secrets)
    print(f"archived {len(files)} transcript(s) to sessions/")


if __name__ == "__main__":
    main()
