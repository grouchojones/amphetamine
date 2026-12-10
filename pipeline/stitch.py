"""Join opening, scene 1 and the Man's entrance two ways.  python pipeline/stitch.py --label stitch-a
continuous.wav: beds cross-fade, music kept on one beat and chord grid, no silence. separated.wav: each piece whole, a beat of silence between.
No line is cut, moved inside its scene or processed; the entrance gets one gain so its bed matches scene 1's.
"""
import argparse, datetime, hashlib, json
from pathlib import Path
import numpy as np, soundfile as sf
ROOT = Path(__file__).resolve().parent.parent; sr = 44100; BAR = 16 * 60 / 124   # one Am/F cycle
ap = argparse.ArgumentParser(); ap.add_argument("--label", required=True); ap.add_argument("--gap", type=float, default=2.0); ap.add_argument("--entrance", default="takes/2026-12-01-entrance-b"); ap.add_argument("--entrance-beats", type=int, default=0, help="the entrance this many beats after six bars of scene 1 (whole beats keep the music on its grid)"); ap.add_argument("--scene1", default="takes/2026-11-30-scene1-ab"); ap.add_argument("--opening", default="takes/2026-12-01-opening-no-sigh"); ap.add_argument("--rough", default="takes/2026-12-01-rough-no-sigh"); ap.add_argument("--mix", default="takes/2026-12-01-mix-no-sigh"); ap.add_argument("--entrance-gain", type=float, default=.79); a = ap.parse_args()
P = [f"{a.opening}/opening.wav", f"{a.scene1}/scene.wav", f"{a.entrance}/entrance.wav"]
O, S, E = (sf.read(ROOT / p)[0] for p in P); E = E * a.entrance_gain
J = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
beat0 = J(f"{a.opening}/manifest.json")["soliloquy_starts_s"] + J(f"{a.mix}/manifest.json")["music_at_s"]
last = J(f"{a.rough}/manifest.json")["parts"][-1]; ghost_end = J(f"{a.opening}/manifest.json")["soliloquy_starts_s"] + 5 + last["starts_at_s"] + last["trim_s"][1] - last["trim_s"][0]
s0 = beat0 + BAR * np.ceil((ghost_end + 1 - beat0) / BAR); e0 = s0 + BAR * 6 + a.entrance_beats * BAR / 16
d = S - sf.read(ROOT / f"{a.scene1}/stem-bed.wav")[0]; k = np.where(np.abs(d).max(1) > .01)[0]; her_end = s0 + k[-1] / sr
assert her_end < e0 + .3, (her_end, e0)
def cross(x, up0, up1, dn0, dn1):  # seconds within the piece; equal-power
    t = np.arange(len(x)) / sr; u = np.clip((t - up0) / max(up1 - up0, 1e-6), 0, 1) if up1 else np.ones(len(x)); v = np.clip((dn1 - t) / (dn1 - dn0), 0, 1) if dn1 else np.ones(len(x))
    return x * (np.sin(np.pi / 2 * u) * np.sin(np.pi / 2 * v))[:, None]
n = int((e0 + len(E) / sr) * sr) + 1; m = np.zeros((n, 2))
def put(x, at): i = int(round(at * sr)); m[i:i + len(x)] += x[:n - i]
put(cross(O, 0, 0, s0 + 2, s0 + 6.6), 0)              # gone before her first line at s0 + 7
put(cross(S, 0, 4.0, e0 - s0 + .5, e0 - s0 + 4.0), s0)
put(cross(E, 0, 1.5, 0, 0), e0)
pk = float(np.abs(m).max()); g = min(1, .97 / pk); m *= g
Z = np.zeros((int(a.gap * sr), 2)); sep = np.concatenate([O, Z, S, Z, E]); out = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"; out.mkdir(exist_ok=False)
sf.write(out / "continuous.wav", m, sr, subtype="PCM_16"); sf.write(out / "separated.wav", sep, sr, subtype="PCM_16")
H = lambda p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
man = {"run": out.name, "tool": "pipeline/stitch.py", "tool_sha256": H("pipeline/stitch.py"), "args": vars(a), "inputs": {p: H(p) for p in P}, "gain": round(g, 4),
       "continuous": {"scene1_at_s": round(s0, 2), "entrance_at_s": round(e0, 2), "ghost_ends_s": round(ghost_end, 2), "her_first_line_s": round(s0 + 7, 2), "her_last_word_ends_s": round(her_end, 2), "sorted_s": round(e0 + 5, 2)},
       "separated": {"scene1_at_s": round(len(O) / sr + a.gap, 2), "entrance_at_s": round((len(O) + len(S)) / sr + 2 * a.gap, 2)}}
(out / "manifest.json").write_text(json.dumps(man, indent=2) + "\n"); print(json.dumps(man["continuous"]), man["separated"], "gain", g, "len", n / sr, len(sep) / sr)
e = lambda y: round(float(20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-9)), 1)
for nm, c in (("join1", ghost_end), ("join2", her_end)): print(nm, [e(m[int((c + q) * sr):int((c + q + 1) * sr)]) for q in range(-1, 12)])
w = lambda y: e(y[np.abs(y).max(1) > .02]); print("Woman S1-12", w(d[int(42.66 * sr):k[-1]]), "Woman in entrance", w(E[int(7.81 * sr):int(9.1 * sr)]), "scene bed", e(S[int(47 * sr):int(49 * sr)]), "entrance bed", e(E[int(33 * sr):int(34 * sr)]))
