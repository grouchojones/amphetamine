"""Transcript for an episode: script wording, ASR timing. Lines (speaker, text) and sound cues (time, text) come from a
JSON file; each line's start/end are its words' times in the episode's Fish ASR (asr.json), aligned to the text.
Writes transcript.txt ([m:ss] SPEAKER: line) and transcript.srt (numbered blocks, speaker in caps, cues in brackets).

    python pipeline/ep_transcript.py direction/ep1-transcript.json takes/2026-12-05-ep1-a <asr.json>
"""
import difflib, json, re, sys
from pathlib import Path

spec, d, asr = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")), Path(sys.argv[2]), json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
A = next(iter(asr["results"].values()))
num = {"11": "eleven", "30": "thirty", "1221": "twelve twenty one"}
norm = lambda s: re.sub(r"[^a-z0-9' ]", " ", s.lower().replace("\u2019", "'").replace("tranquiliser", "tranquilizer").replace("ix ", "the ninth ")
                        .replace("st peter", "saint peter").replace("1,748,000", "1 748 000").replace("luv", "love").replace("who're", "who are").replace("whizz", "whiz").replace("humph", "hmm").replace("innit", "in it").replace("vic20", "vic 20").replace("dance floor", "dancefloor").replace("11235", "one one two three five")).split()
W = [(w, s) for s in A["segments"] for w in norm(s["text"])]
R, own = [], []
for j, (_, text) in enumerate(spec["lines"]):
    for w in norm(text): R.append(w); own.append(j)
mp = {}
for x, y, m in difflib.SequenceMatcher(None, R, [w for w, _ in W], autojunk=False).get_matching_blocks(): mp.update({x + q: y + q for q in range(m)})
rows = []
for j, (who, text) in enumerate(spec["lines"]):
    idx = [mp[i] for i in range(len(R)) if own[i] == j and i in mp]
    assert idx, f"line {j} not found: {text}"
    s0 = W[min(idx)][1]; t0 = s0["start"]
    nxt = W[min(idx) + 1][1] if min(idx) + 1 < len(W) else s0
    if s0["end"] - s0["start"] > 1.2 or nxt["start"] - s0["start"] > 1.2:   # ASR stretches a first word over a pause
        t0 = max(s0["end"], nxt["start"]) - .3
    rows.append((t0, W[max(idx)][1]["end"], who, text))
for t0, t1, text in spec["cues"]: rows.append((t0, t1, None, f"[{text}]"))
rows.sort(key=lambda r: r[0])
ts = lambda t: "%02d:%02d:%02d,%03d" % (t // 3600, t % 3600 // 60, t % 60, round(t % 1 * 1000) % 1000)
srt, txt = [], []
for k, (t0, t1, who, text) in enumerate(rows, 1):
    line = f"{who}: {text}" if who else text
    srt.append(f"{k}\n{ts(t0)} --> {ts(max(t1, t0 + 1.0))}\n{line}\n")
    txt.append(f"[{int(t0 // 60)}:{int(t0 % 60):02d}] {line}")
(d / "transcript.srt").write_text("\n".join(srt), encoding="utf-8", newline="\n")
(d / "transcript.txt").write_text(spec.get("header", "") + "\n".join(txt) + "\n", encoding="utf-8", newline="\n")
print("\n".join(txt))
