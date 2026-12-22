"""Acknowledgements: the Man, then the Ghost, out of the play: dry, close, centred, no room, over the night wind carried on
from the play's coda. Each speaker's part is one continuous take (direction/acknowledgements.json), cut at its paragraphs.

    python pipeline/acks.py --man takes/2026-12-05-ack-m/ACK-M-t02.wav --ghost takes/2026-12-05-ack-g/ACK-G-t01.wav --label acks-a

Paragraph times come from Fish ASR word times (asr.json beside each take), aligned to the text.
"""
import argparse, datetime, difflib, hashlib, json, re
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt

ROOT = Path(__file__).resolve().parent.parent; sr = 44100
ap = argparse.ArgumentParser(); ap.add_argument("--man", required=True); ap.add_argument("--ghost", required=True)
ap.add_argument("--voice-db", type=float, default=-19.0, help="active RMS of each part, dBFS (the play's voices sit about here)")
ap.add_argument("--ghost-db", type=float, default=-19.0)
ap.add_argument("--para-gap", type=float, default=0.9); ap.add_argument("--speaker-gap", type=float, default=1.6)
ap.add_argument("--lead", type=float, default=2.5); ap.add_argument("--tail", type=float, default=4.0)
ap.add_argument("--wind-db", type=float, default=4.0, help="the wind at the start, as the coda left it (dB on the stem)")
ap.add_argument("--wind-under-db", type=float, default=-4.0, help="the wind under the voices")
ap.add_argument("--wind-offset", type=float, default=4.0); ap.add_argument("--label", required=True)
ap.add_argument("--drop", default="", help="paragraphs left out, e.g. M1 (0-based); --ghost none leaves out the Ghost's part")
ap.add_argument("--end-after", nargs="*", default=[], help="end a paragraph after a word, e.g. M3:hopkins (the rest of it cut)")
ap.add_argument("--insert", nargs="*", default=[], help="a paragraph from its own take, after a paragraph: M7:takes/.../X.wav (2026-12-20, the places)")
ap.add_argument("--spec", default="direction/acknowledgements.json", help="the text (2026-12-21: acknowledgements-v2.json, the one-pass re-record)")
a = ap.parse_args()
DROP = set(filter(None, a.drop.split(","))); ENDS = {e.split(":")[0]: e.split(":")[1].lower() for e in a.end_after}
S = json.loads((ROOT / a.spec).read_text(encoding="utf-8"))
H = lambda p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
norm = lambda s: re.sub(r"[^a-z0-9' ]", " ", re.sub(r"\[[^\]]*\]", "", s.lower().replace("’", "'").replace("'cause", "cos")
                                                    .replace("civilisation", "civilization").replace("acknowledgments", "acknowledgements"))).split()


def act(y):
    e = np.sqrt((y[:len(y) // 441 * 441].reshape(-1, 441) ** 2).mean(1)); e = e[e > .2 * np.percentile(e, 95)]; return np.sqrt((e ** 2).mean())


def paragraphs(take, lines):
    """[start, end] of each paragraph in the take, from its ASR word times aligned to the text."""
    p = ROOT / take; A = json.loads((p.parent / "asr.json").read_text(encoding="utf-8"))["results"][p.name]
    T = [s for s in A["segments"] if norm(s["text"]) for _ in norm(s["text"])]; Hw = [w for s in A["segments"] for w in norm(s["text"])]
    R, own = [], []
    for j, l in enumerate(lines):
        for w in norm(l): R.append(w); own.append(j)
    mp = {}
    for x, y, m in difflib.SequenceMatcher(None, R, Hw, autojunk=False).get_matching_blocks(): mp.update({x + q: y + q for q in range(m)})
    out = []
    for j in range(len(lines)):
        idx = [mp[i] for i in range(len(R)) if own[i] == j and i in mp]; out.append([T[min(idx)]["start"], T[max(idx)]["end"]])
    return out


def part(take, lines, db, who="M"):
    x, s = sf.read(ROOT / take); assert s == sr; x = x if x.ndim == 1 else x.mean(1)
    x = sosfilt(butter(1, 90, "high", fs=sr, output="sos"), x); x = x * 10 ** (db / 20) / act(x)   # one gain for the part: its own dynamics kept
    P = paragraphs(take, lines); segs = []
    # cut each boundary in the longest silence near it, not at the ASR word times: on acks-b they ended "1985" 0.7 s early
    # and the cut split the word (director: "there is a break in 1985")
    h = int(.01 * sr); e = 20 * np.log10(np.sqrt((x[:len(x) // h * h].reshape(-1, h) ** 2).mean(1)) + 1e-9); quiet = e < e.max() - 45
    cuts = []
    for j in range(len(P) - 1):
        for back in (.1, 1.0):   # 2026-12-21: ASR can stamp a word's end as late as the next word's start (ack-m-onepass "1985"); if no pause is found, look 1 s further back
            lo, hi = int((P[j][1] - back) * 100), int((P[j + 1][0] + 1.5) * 100); best = (0, lo, lo)
            k = lo
            while k < hi:
                if quiet[k]:
                    m = k
                    while m < hi and quiet[m]: m += 1
                    if m - k > best[0]: best = (m - k, k, m)
                    k = m
                else: k += 1
            if best[0] >= 15: break
        assert best[0] >= 15, f"no pause between paragraphs {j} and {j + 1}"
        cuts.append(((best[1] + best[2]) / 2) / 100)
    B = [0.0] + cuts + [len(x) / sr]
    A = json.loads(((ROOT / take).parent / "asr.json").read_text(encoding="utf-8"))["results"][Path(take).name]["segments"]
    for j in range(len(P)):
        e1 = B[j + 1]
        if f"{who}{j}" in ENDS:   # 2026-12-19, director: cut 'He called it that. Not me.' and 'Make of that what you will.': end in the pause after the word
            w = [s_ for s_ in A if P[j][0] <= s_["start"] <= P[j][1] and ENDS[f"{who}{j}"] in norm(s_["text"])][-1]
            m0 = int(w["end"] * 100); m1 = m0
            while not quiet[m0] and m0 < m1 + 30: m0 += 1
            m1 = m0
            while quiet[m1]: m1 += 1
            assert m1 - m0 >= 10, f"no pause after {ENDS[f'{who}{j}']}"; e1 = (m0 + m1) / 2 / 100
        y = x[int(B[j] * sr):int(e1 * sr)].copy()
        q = np.flatnonzero(~quiet[int(B[j] * 100):int(B[j + 1] * 100)])   # trim to the voice, keeping 0.12 s / 0.3 s of air
        y = y[max(0, int((q[0] / 100 - .12) * sr)):int((q[-1] / 100 + .3) * sr)].copy(); r = int(.01 * sr)
        y[:r] *= np.linspace(0, 1, r); y[-r:] *= np.linspace(1, 0, r); segs.append(y)
    return segs, P


man, Pm = part(a.man, S["M_lines"], a.voice_db); gho, Pg = part(a.ghost, S["G_lines"], a.ghost_db, "G") if a.ghost != "none" else ([], [])
def single(take, db):
    """a whole take as one paragraph: same high-pass and level rule as part(), trimmed to the voice with the same air.
    take@t0,t1 (2026-12-21): only that span of it, its level still set on the whole take"""
    take, sp = (take.split("@") + [None])[:2]
    x, s_ = sf.read(ROOT / take); assert s_ == sr; x = x if x.ndim == 1 else x.mean(1)
    x = sosfilt(butter(1, 90, "high", fs=sr, output="sos"), x); x = x * 10 ** (db / 20) / act(x)
    if sp: t0, t1 = map(float, sp.split(",")); x = x[int(t0 * sr):int(t1 * sr)].copy(); r = int(.01 * sr); x[:r] *= np.linspace(0, 1, r); x[-r:] *= np.linspace(1, 0, r)
    h = int(.01 * sr); e = 20 * np.log10(np.sqrt((x[:len(x) // h * h].reshape(-1, h) ** 2).mean(1)) + 1e-9); q = np.flatnonzero(e >= e.max() - 45)
    y = x[max(0, int((q[0] / 100 - .12) * sr)):int((q[-1] / 100 + .3) * sr)].copy(); r = int(.01 * sr)
    y[:r] *= np.linspace(0, 1, r); y[-r:] *= np.linspace(1, 0, r); return y
INS = {}
for e in a.insert: k_, p_ = e.split(":", 1); INS.setdefault(k_, []).append(p_)
man = [z for j, y in enumerate(man) for z in ([y] if f"M{j}" not in DROP else []) + [single(p_, a.voice_db) for p_ in INS.get(f"M{j}", [])]]; gho = [y for j, y in enumerate(gho) if f"G{j}" not in DROP]
t, placed = a.lead, []
for k, segs in (("M", man), ("G", gho)):
    if k == "G" and segs: t += a.speaker_gap - a.para_gap
    for y in segs: placed.append((k, t, y)); t += len(y) / sr + a.para_gap
t_end = t - a.para_gap; n = int((t_end + a.tail) * sr); tt = np.arange(n) / sr
voice = np.zeros(n)
for _, at, y in placed: i = int(at * sr); voice[i:i + len(y)] += y[:n - i]
o = int(a.wind_offset * sr); W = sf.read(ROOT / "takes/2026-11-30-ambience-c/stem-wind.wav")[0][o:o + n]
assert len(W) == n, "wind too short"
g_db = np.interp(tt, [0, a.lead - .5, a.lead + .5, t_end, t_end + 1.0, n / sr - 2.5, n / sr], [a.wind_db, a.wind_db, a.wind_under_db, a.wind_under_db, a.wind_db, a.wind_db, a.wind_db])
W = W * (10 ** (g_db / 20) * np.clip((n / sr - tt) / 2.5, 0, 1))[:, None]
mix = np.stack([voice, voice], 1) + W * .79      # the wind at the play's final gain, so it continues from the coda's level
pk = float(np.abs(mix).max()); g = min(1, .97 / pk); mix *= g
out = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"; out.mkdir(exist_ok=False); sf.write(out / "acks.wav", mix, sr, subtype="PCM_16")
(out / "manifest.json").write_text(json.dumps({"run": out.name, "tool": "pipeline/acks.py", "tool_sha256": H("pipeline/acks.py"), "args": vars(a),
    "inputs": {p: H(p) for p in (a.man, a.ghost, a.spec, *[e.split(":", 1)[1].split("@")[0] for e in a.insert]) if p != "none"}, "paragraphs_s": {"M": Pm, "G": Pg},
    "placed": [{"voice": k, "at_s": round(at, 2), "len_s": round(len(y) / sr, 2)} for k, at, y in placed], "gain": round(g, 4), "length_s": round(n / sr, 2)},
    indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(out.name, "length", round(n / sr, 1), "gain", round(g, 3), [(k, round(at, 1)) for k, at, _ in placed])
