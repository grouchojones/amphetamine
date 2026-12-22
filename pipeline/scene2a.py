"""Scene 2a, the window: assemble from a cue list. Voices: trims, 5 ms fades, pan, gain and the shared room only.
    python pipeline/scene2a.py direction/scene2a-cues.json --label s2a-mix-a
Cue rows, in time order: ["G"|"M"|"W", file, gap_after] for a line; ["X", file, [[voice, t0, t1], ...], gap_after] for an exchange take,
cut into turns at given times, one gain for the whole take (levels["X"]); turns run on back to back, and a turn may add {"file", "match": [t0, t1] of the turn it replaces, "offset_db", "gap_before"}; ["sfx", name, at_offset, dB] places a sound relative to the start of the NEXT line; ["wind_drop", at_offset, dB].
Ghost: off his chair, in the room, centre-right, his scene-1 level. Woman left, Man right, as in the entrance.
"""
import argparse, datetime, hashlib, json
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
import sfx, thunder, traffic, birds
ROOT = Path(__file__).resolve().parent.parent; sr = 44100
ap = argparse.ArgumentParser(); ap.add_argument("cues", type=Path); ap.add_argument("--label", required=True); ap.add_argument("--line-stems", action="store_true", help="also write each placed line, final gain applied, to lines/ (render pass audit)"); a = ap.parse_args()
C = json.loads(a.cues.read_text(encoding="utf-8")); H = lambda p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
rng = np.random.default_rng(1998); L = int(.55 * sr); ir = rng.standard_normal((L, 2)) * np.exp(-np.arange(L) / sr * 9)[:, None]
for d, g in ((.011, .5), (.019, .4), (.031, .3), (.047, .2)): ir[int(d * sr), 0] += g * 8; ir[int((d + .004) * sr), 1] += g * 8
ir = sosfilt(butter(2, 5200, fs=sr, output="sos"), ir, axis=0); ir *= .16 / np.sqrt((ir ** 2).sum(0))
PLACE = {"W": (.92, .62, 1.6, True), "M": (.62, .92, 1.6, False), "G": (.72, .86, C.get("ghost_room", 1.0), False)}
LEVEL = C["levels"]   # active RMS dBFS before the final gain, per voice
def act(y):
    e = np.sqrt((y[:len(y) // 441 * 441].reshape(-1, 441) ** 2).mean(1)); e = e[e > .2 * np.percentile(e, 95)]; return np.sqrt((e ** 2).mean())
def trim(x, db=45):
    n = sr // 100; e = 20 * np.log10(np.sqrt((x[:len(x)//n*n].reshape(-1, n) ** 2).mean(1)) + 1e-9); k = np.where(e > np.percentile(e, 95) - db)[0]
    y = x[max(0, k[0] - 2) * n:min(len(x), (k[-1] + 6) * n)].copy(); r = np.linspace(0, 1, sr // 200); y[:len(r)] *= r; y[-len(r):] *= r[::-1]; return y
SPACE = {"intimate": (-3.0, .25, None), "close": (1.0, .45, None), "window": (-2.5, 1.5, 4500), "dry": (1.5, .25, None), "nearer": (.5, .67, None)}   # 2n: (dB, wet x, lowpass Hz): her caress close to the Ghost, then the window; the hiding hush; the dark; nearer: half a step closer than the room, her own pan (render pass 2, the closing line)
def place(y, v, level=None, gain=None, space=None):
    l, r, wet, filt = PLACE[v]; y = y * gain if gain is not None else y * 10 ** ((LEVEL[v] if level is None else level) / 20) / act(y)
    if space:
        sd, sw, lp = SPACE[space]; y = y * 10 ** (sd / 20); wet *= sw
        if lp: y = sosfilt(butter(2, lp, fs=sr, output="sos"), y)
        if space in ("close", "intimate") and v == "W": l, r = .82, .80   # leaning across to the Ghost's chair
    if v == "G" and C.get("ghost_away"): y = sosfilt(butter(2, 3200, fs=sr, output="sos"), y); wet *= 1.4   # over his shoulder: duller direct sound, more room
    if filt: y = sosfilt(butter(1, 7500, fs=sr, output="sos"), sosfilt(butter(1, 110, "high", fs=sr, output="sos"), y))
    z = np.zeros((len(y) + L, 2)); z[:len(y)] += np.stack([y * l, y * r], 1); w = np.stack([fftconvolve(y, ir[:, c])[:len(y) + L] for c in (0, 1)], 1); z[:len(w)] += w * wet; return z
def rd(p):
    x, s = sf.read(ROOT / p); assert s == sr; return x if x.ndim == 1 else x.mean(1)
t, voice, fx, rows, pend = C["lead"], [], [], [], []
for c in C["cues"]:
    if c[0] in ("sfx", "wind_drop"): pend.append(c); continue
    for p in pend: fx.append((t + (p[2] if p[0] == "sfx" else p[1]), p));
    pend = []
    if c[0] == "X":
        x = rd(c[1]); turns = c[2]; gx = 10 ** (LEVEL["X"] / 20) / act(x)   # one gain: the exchange keeps its own dynamics
        at = t
        for tr in turns:
            v, t0, t1 = tr[:3]; o = tr[3] if len(tr) > 3 else {}
            src = o.get("file", c[1]); xs = x if src == c[1] else rd(src)
            y = xs[int(t0 * sr):int(t1 * sr)].copy(); r = np.linspace(0, 1, sr // 200); y[:len(r)] *= r; y[-len(r):] *= r[::-1]
            g = gx
            if "match" in o:   # a turn from another take: its level set against the turn it replaces, plus an offset
                m0, m1 = o["match"]; g = gx * act(x[int(m0 * sr):int(m1 * sr)]) / act(y) * 10 ** (o.get("offset_db", 0) / 20)
            g *= 10 ** (o.get("gain_db", 0) / 20)   # 2n: a whole side as one take; per-voice trim, its dynamics kept
            for c0, c1 in sorted(o.get("cut", []), reverse=True):   # 2026-12-21: words cut out in the edit, after the gain is set on the whole turn; 5 ms ramps either side of the join
                i0, i1 = int((c0 - t0) * sr), int((c1 - t0) * sr); q = sr // 200; y[i0 - q:i0] *= np.linspace(1, 0, q); y[i1:i1 + q] *= np.linspace(0, 1, q); y = np.concatenate([y[:i0], y[i1:]])
            at += o.get("gap_before", 0)
            voice.append((at, place(y, v, gain=g, space=o.get("space")))); rows.append({"voice": v, "file": src, "sha256": H(src), "span_s": [t0, t1], "at_s": round(at, 2), **{k: v_ for k, v_ in o.items() if k != "file"}})
            at += len(y) / sr
        t = at + c[3]
    else:
        oc = c[4] if len(c) > 4 else {}; y = trim(rd(c[1])); voice.append((t, place(y, c[0], c[3] if len(c) > 3 else None, space=oc.get("space")))); rows.append({"voice": c[0], "file": c[1], "sha256": H(c[1]), "at_s": round(t, 2)}); t += len(y) / sr + c[2]
for p in pend: fx.append((t + (p[2] if p[0] == "sfx" else p[1]), p))
BO = C.get("blackout")   # 2n: {"after": s after the last line, "hold": s}: everything cut dead, then true silence
t_bo = (t + BO["after"]) if BO else None   # t: the end of the last line plus its gap_after (set that to 0)
n = int(((t_bo + BO["hold"]) if BO else (t + C["tail"])) * sr); tt = np.arange(n) / sr; mix = np.zeros((n, 2))
for at, z in voice: i = int(at * sr); k = min(len(z), n - i); mix[i:i + k] += z[:k]
o = int(C["bed_offset"] * sr); st = {k: sf.read(ROOT / C["ambience"] / f"stem-{k}.wav")[0][o:o + n] for k in ("wind", "traffic", "horns", "music", "bass")}
assert all(len(v) == n for v in st.values()), "ambience too short"
S = np.zeros((n, 2)); placed = []
def put(x, at):
    i = int(at * sr); j0 = max(0, -i); i = max(i, 0); k = max(0, min(len(x) - j0, n - i)); S[i:i + k] += x[j0:j0 + k]
for at, p in fx:
    if p[0] == "wind_drop":
        g = np.interp(tt, [at - 1.5, at], [1, 10 ** (p[2] / 20)]); st["wind"] = st["wind"] * g[:, None]; placed.append({"cue": "wind_drop", "at_s": round(at, 2), "db": p[2]}); continue
    name, db = p[1], p[3]
    x = {"siren": lambda: sfx.siren(sr, db), "siren_pass": lambda: sfx.siren_pass(sr, db, **(p[4] if len(p) > 4 else {})), "bark": lambda: sfx.bark(sr, db), "flicker": lambda: sfx.flicker(sr, db), "buzz": lambda: sfx.buzz(sr, db), "pour": lambda: sfx.pour(sr, db), "thunder": lambda: thunder.peal(sr, db, 1852), "strike": lambda: thunder.strike(sr, db, **(p[4] if len(p) > 4 else {})),
        "thud": lambda: thunder.strike(sr, db, rolls=thunder.THUD, body_lev=.5, crack_db=-6, seconds=12.0),
        "roll": lambda: thunder.roll(sr, db, **(p[4] if len(p) > 4 else {})),
        "boom": lambda: thunder.boom(sr, db, **(p[4] if len(p) > 4 else {})),
        "real": lambda: thunder.real(sr, db, **p[4]),
         "bird": lambda: birds.single(sr, db, **(p[4] if len(p) > 4 else {})), "chorus": lambda: birds.chorus(sr, db=db, **(p[4] if len(p) > 4 else {})), "car": lambda: traffic.cars(int(9 * sr), sr, [4.5], db, 7004, hum_db=-90), "doof": lambda: sfx.doof(sr, db, seconds=n / sr - at), "doof_under": lambda: sfx.doof(sr, db, seconds=n / sr - at, settle_db=0.0, hold=(1.0, 1.5, 2.0), **(p[4] if len(p) > 4 else {})), "click": lambda: sfx.click(sr, db), "door_slam": lambda: sfx.door_slam(sr, db), "heaven_door": lambda: sfx.heaven_door(sr, db), "sirens_arrive": lambda: sfx.sirens_arrive(sr, db, **(p[4] if len(p) > 4 else {})), "car_doors": lambda: sfx.car_doors(sr, db, **(p[4] if len(p) > 4 else {}))}.get(name)
    if x is None:   # a file: far-off voices
        y = rd(name); y = sosfilt(butter(2, (180, 1700), "band", fs=sr, output="sos"), y); y = y * 10 ** (db / 20) / act(y)
        Lr = int(1.6 * sr); irr = np.random.default_rng(7005).standard_normal((Lr, 2)) * np.exp(-np.arange(Lr) / sr * 2.6)[:, None]; irr /= np.sqrt((irr ** 2).sum(0))
        x = np.stack([y * .3, y * .45], 1) + np.stack([fftconvolve(y, irr[:, c])[:len(y)] for c in (0, 1)], 1) * .8; x = x * np.clip((len(x) / sr - np.arange(len(x)) / sr) / .8, 0, 1)[:, None]
        placed.append({"cue": name, "sha256": H(name), "at_s": round(at, 2), "db": db})
    else:
        x = x(); placed.append({"cue": name, "at_s": round(at, 2), "db": db})
    put(x, at)
for k_ in C.get("mute_bed", []): st[k_] = st[k_] * 0   # e.g. the doof-doof stands in for the distant music
bed = sum(st.values()) * np.clip(np.minimum((tt - C.get("bed_delay", 0.0)) / C.get("bed_fade_in", .5), (n / sr - tt) / 2), 0, 1)[:, None]   # bed_delay: silent until the previous piece's bed starts fading out   # linear: the same bed under the last piece sums to one
mix = (mix + S + bed) * C["gain"]
if BO:   # a cut, not a fade: 5 ms so it does not click
    i = int(t_bo * sr); r = int(.005 * sr); w = np.ones(n); w[i:i + r] = np.linspace(1, 0, r)[:len(w[i:i + r])]; w[i + r:] = 0; mix *= w[:, None]; S *= w[:, None]
CO = C.get("coda")   # 2n, director: after the blackout's silence the doof comes back and fades into the keening wind,
if CO:               # the transition to the acknowledgments. In scene.wav only (not stem-sfx), so the stitcher keeps it.
    nd, nx, nw = (int(CO[k] * sr) for k in ("doof_s", "xfade", "wind_s")); Lc = nd + nx + nw
    D = sfx.doof(sr, CO["doof_db"], seconds=(nd + nx) / sr, settle_db=0.0, hold=(CO.get("doof_rise", 1.0), 1.5, 2.0))   # its own 3 s fade at the end: the crossfade
    wo = int(CO["wind_offset"] * sr); Wd = sf.read(ROOT / C["ambience"] / "stem-wind.wav")[0][wo:wo + nx + nw] * 10 ** (CO["wind_gain_db"] / 20)
    tw = np.arange(nx + nw) / sr; Wd = Wd * (np.clip(tw / (nx / sr), 0, 1) * np.clip(((nx + nw) / sr - tw) / CO["wind_fade"], 0, 1))[:, None]
    co = np.zeros((Lc, 2)); co[:len(D)] += D; co[nd:nd + len(Wd)] += Wd
    BD = CO.get("bird")   # v5: silence after the blackout, then a single bird, close, held; then (doof: true) the doof and wind, or straight on
    if BD:
        bz = birds.single(sr, BD["db"], dist=BD.get("dist", .15), seed=BD.get("seed", 13), species="robin", phrases=BD.get("phrases", 2), pan=BD.get("pan", .3))
        bz = np.concatenate([np.zeros((int(BD["silence"] * sr), 2)), bz, np.zeros((int(BD["hold"] * sr), 2))])
        co = np.concatenate([bz, co]) if CO.get("doof", True) else bz; Lc = len(co)
    mix = np.concatenate([mix, co * C["gain"]]); S = np.concatenate([S, np.zeros((Lc, 2))])
pk = float(np.abs(mix).max()); g = min(1, .97 / pk); mix *= g
out = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"; out.mkdir(exist_ok=False)
if a.line_stems:   # each line as it sits in scene.wav (same gains, pre-PCM): scene.wav = sum(lines) + stem-sfx + bed, to rounding
    (out / "lines").mkdir()
    for j, (at, z) in enumerate(voice): np.save(out / "lines" / f"{j:02d}-{rows[j]['voice']}.npy", (z * C["gain"] * g).astype(np.float32)); rows[j]["sample"] = int(at * sr)
sf.write(out / "scene.wav", mix, sr, subtype="PCM_16"); sf.write(out / "stem-sfx.wav", S * C["gain"] * g, sr, subtype="PCM_16")
(out / "manifest.json").write_text(json.dumps({"run": out.name, "tool": "pipeline/scene2a.py", "tool_sha256": H("pipeline/scene2a.py"), "sfx_sha256": H("pipeline/sfx.py"),
    "cues_file": a.cues.as_posix(), "cues": C, "lines": rows, "sfx": placed, "final_gain": round(float(C["gain"] * g), 4)}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print("length", round(n / sr, 1), "gain", round(g, 3), [(r["voice"], r["at_s"]) for r in rows], [(p["cue"][-20:], p["at_s"]) for p in placed])
