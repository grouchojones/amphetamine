"""Put an exchange's two voices where they belong before the swell: the Woman as in scene 1 (left, in the room), the Man right, in the same room.
    python pipeline/place_exchange.py takes/<exchange run> --woman-level -24.4 --label entrance-c   [then entrance settings as entrance_mix.py]
Turns are split at the pauses. Pan, gain, distance filter and room only; timing unchanged except silence added with --insert. --slam: the door slams and cuts the swell. Swell, crowd and bed are entrance_mix's.
"""
import argparse, datetime, hashlib, json
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
import door
ROOT = door.ROOT; sr = 44100
ap = argparse.ArgumentParser(); ap.add_argument("run", type=Path); ap.add_argument("--entrance", default="takes/2026-12-01-entrance-b"); ap.add_argument("--final-gain", type=float, default=.79)
ap.add_argument("--woman-level", type=float, required=True, help="active RMS after --final-gain, dBFS, per channel mean"); ap.add_argument("--label", required=True)
ap.add_argument("--drop", help="A: cut the exchange from A seconds for a whole number of beats (--drop-beats), so the bed keeps its beat; later turns move up"); ap.add_argument("--drop-beats", type=int, default=3)
ap.add_argument("--insert", nargs="*", default=[], help="TURN=SECONDS: silence before that turn (0-based)")
ap.add_argument("--slam", type=float, help="seconds after the end of the turn before --slam-turn: the door slams, cutting the swell"); ap.add_argument("--slam-turn", type=int, default=2); ap.add_argument("--slam-peak", type=float, default=.9)
a = ap.parse_args()
H = lambda p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
x, _ = sf.read(a.run / "exchange.wav"); E = json.loads((ROOT / a.entrance / "manifest.json").read_text(encoding="utf-8")); A = E["args"]
assert E["take_sha256"] == hashlib.sha256((a.run / "exchange.wav").read_bytes()).hexdigest()
rows = json.loads((a.run / "who-voice.json").read_text(encoding="utf-8"))["exchange.wav"]
assert all((r["score"] > 0) == (r["want"] == "M") for r in rows)
if a.drop:   # 2026-12-06, director on episode 1: cut "when it's happening there" from "So why are you here, when it's happening there?"
    d0 = float(a.drop); dl = a.drop_beats * door.BEAT; i0, i1 = int(d0 * sr), int((d0 + dl) * sr)
    assert np.abs(x[i0:i0 + 441]).max() < .01 and np.abs(x[i1 - 441:i1]).max() < .01, "drop must start and end in silence"
    x = np.concatenate([x[:i0], x[i1:]])
    for r in rows:
        r["t"] = [min(q, d0) if q <= d0 + dl else q - dl for q in r["t"]]
def cut(p, q):  # quietest 10 ms between two turns
    i = np.arange(int(max(0, p - .15) * sr), int(min(len(x) / sr, q + .05) * sr) - 441, 110); return int(i[np.argmin([(x[k:k+441] ** 2).mean() for k in i])] + 220)
C = [0] + [cut(u["t"][1], v["t"][0]) for u, v in zip(rows, rows[1:])] + [len(x)]
INS = {int(k): float(v) for k, v in (q.split("=") for q in a.insert)}
vo = {"M": [], "W": []}; starts = []; pos = 0
for k, (r, i, j) in enumerate(zip(rows, C, C[1:])):
    g = int(round(INS.get(k, 0) * sr)); z = np.zeros(g)
    for v in vo: vo[v].append(z)
    pos += g; starts.append(pos / sr)
    for v in vo: vo[v].append(x[i:j] if v == r["want"] else np.zeros(j - i))
    pos += j - i
vo = {v: np.concatenate(p) for v, p in vo.items()}; x = vo["M"] + vo["W"]
# the room of scene.py, same seed
rng = np.random.default_rng(1998); L = int(.55 * sr); ir = rng.standard_normal((L, 2)) * np.exp(-np.arange(L) / sr * 9)[:, None]
for d, g in ((.011, .5), (.019, .4), (.031, .3), (.047, .2)): ir[int(d * sr), 0] += g * 8; ir[int((d + .004) * sr), 1] += g * 8
ir = sosfilt(butter(2, 5200, fs=sr, output="sos"), ir, axis=0); ir *= .16 / np.sqrt((ir ** 2).sum(0))
def room(y, l, r, filt):
    if filt: y = sosfilt(butter(1, 7500, fs=sr, output="sos"), sosfilt(butter(1, 110, "high", fs=sr, output="sos"), y))
    z = np.zeros((len(y) + L, 2)); z[:len(y)] += np.stack([y * l, y * r], 1); w = np.stack([fftconvolve(y, ir[:, c])[:len(y) + L] for c in (0, 1)], 1); z[:len(w)] += w * 1.6; return z
act = lambda z: (lambda e: np.sqrt((e[e > .2 * np.percentile(e[e > 0], 95)] ** 2).mean()))(np.sqrt((z[:len(z) // 441 * 441].reshape(-1, 441, 2) ** 2).mean((1, 2))))
w = room(vo["W"], .92, .62, True); wg = 10 ** (a.woman_level / 20) / a.final_gain / act(w); w *= wg
m = room(vo["M"], .62, .92, False); m *= E["voice_gain"] * act(np.stack([vo["M"]] * 2, 1)) / act(m)   # his level as approved
n = int((A["lead"] + len(x) / sr + 3) * sr); t = np.arange(n) / sr; V = np.zeros((n, 2)); i = int(A["lead"] * sr)
for z in (w, m): k = min(len(z), n - i); V[i:i + k] += z[:k]
M0 = sf.read(ROOT / a.entrance / "stem-swell.wav")[0] / E["final_gain"]; M = np.zeros((n, 2)); M[:min(n, len(M0))] = M0[:n]
slam_at = None
if a.slam is not None:   # the turn before --slam-turn ends where its words end
    prev = rows[a.slam_turn - 1]; slam_at = A["lead"] + starts[a.slam_turn - 1] + (prev["t"][1] - C[a.slam_turn - 1] / sr) + a.slam
    M *= np.clip((slam_at + .02 - t) / .02, 0, 1)[:, None]
    s_ = door.slam(sr, np.random.default_rng(2024)) * a.slam_peak; j0 = int(slam_at * sr); k = min(len(s_), n - j0); M[j0:j0 + k] += s_[:k]
o = int(A["bed_offset"] * sr); bed = sum(sf.read(ROOT / A["ambience"] / f"stem-{k}.wav")[0][o:o + n] for k in ("wind", "traffic", "horns", "music", "bass")); bed *= np.clip(np.minimum(t / .5, (n / sr - t) / 2), 0, 1)[:, None]
mix = (V + M + bed) * a.final_gain; assert np.abs(mix).max() <= 1
out = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"; out.mkdir(exist_ok=False); sf.write(out / "entrance.wav", mix, sr, subtype="PCM_16")
lv = lambda z: round(float(20 * np.log10(act(z) * a.final_gain)), 1)
pan = lambda z: [round(float(20 * np.log10(np.sqrt((z[:, c] ** 2).mean()))), 1) for c in (0, 1)]
rep = {"woman_db": lv(w), "man_db": lv(m), "man_as_approved_db": round(float(20 * np.log10(act(np.stack([vo["M"]] * 2, 1)) * E["voice_gain"] * a.final_gain)), 1), "woman_LR": pan(w), "man_LR": pan(m), "turn_cuts_s": [round(c / sr, 3) for c in C], "turn_starts_s": [round(A["lead"] + q, 2) for q in starts], "slam_s": None if slam_at is None else round(slam_at, 2), "peak": round(float(np.abs(mix).max()), 3)}
(out / "manifest.json").write_text(json.dumps({"run": out.name, "tool": "pipeline/place_exchange.py", "tool_sha256": H("pipeline/place_exchange.py"), "door_sha256": H("pipeline/door.py"), "args": {k: str(v) if isinstance(v, Path) else v for k, v in vars(a).items()}, "from_exchange_sha256": E["take_sha256"], "swell_from": a.entrance, "swell_s": E["swell_s"], "measured": rep}, indent=2) + "\n"); print(rep)
