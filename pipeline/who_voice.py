"""Score each turn of exchange takes: does it sound like the Man or the Woman? MFCC Gaussian mixtures trained on known solo audio.
    python pipeline/who_voice.py takes/<run> [...]   (needs who.json's ASR; score > 0 = Man, < 0 = Woman; with a Ghost in the cast, the best of three models)
"""
import difflib, json, re, sys
from pathlib import Path
import librosa, numpy as np, soundfile as sf
from sklearn.mixture import GaussianMixture
W = lambda s: re.sub(r"[^a-z' ]+", " ", re.sub(r"\[[^\]]*\]", " ", s).replace("’", "'").lower()).split()
def feat(x, sr):
    x = librosa.resample(x, orig_sr=sr, target_sr=16000); m = librosa.feature.mfcc(y=x, sr=16000, n_mfcc=20, n_fft=400, hop_length=160)[1:]
    e = librosa.feature.rms(y=x, frame_length=400, hop_length=160)[0][:m.shape[1]]; return m[:, e > .15 * e.max()].T
def rd(p):
    x, sr = sf.read(p); return (x if x.ndim == 1 else x.mean(1)), sr
L = json.loads(Path("casting/scene1-locked.json").read_text(encoding="utf-8"))["takes"]
wf = [L[k] for k in ("S1-01", "S1-03", "S1-06", "S1-08", "S1-12")] + [f"takes/2026-11-30-woman-audition-wa{i}/WA{i}-t0{j}.wav" for i in range(1, 6) for j in (1, 2, 3)]
wf = [p for p in wf if Path(p).exists()]
mx = [rd(f"takes/2026-12-01-man-dlg-t4-n/N-t0{i}.wav") for i in (1, 2)] + [rd("takes/2026-12-01-man-design-c/T4-poet.wav")]
mf = [x[int(4 * s):] if len(x) > 20 * s else x for x, s in mx]
Fw = [feat(*rd(p)) for p in wf]; Fm = [feat(x, s) for x, (_, s) in zip(mf, mx)]
G = lambda F: GaussianMixture(12, covariance_type="diag", reg_covar=1.0, random_state=1).fit(np.vstack(F))
# held-out sanity: solo lines the models did not see, in ~1.5 s pieces
half = [f[:len(f) // 2] for f in Fw], [f[len(f) // 2:] for f in Fw], [f[:len(f) // 2] for f in Fm], [f[len(f) // 2:] for f in Fm]
gw, gm = G(half[0]), G(half[2]); P = lambda F: [gm.score(f[i:i+150]) - gw.score(f[i:i+150]) for f in F for i in range(0, len(f) - 100, 150)]
a, b = P(half[1]), P(half[3]); print("held-out: Woman pieces read as Woman %.2f, Man pieces read as Man %.2f" % (np.mean(np.array(a) < 0), np.mean(np.array(b) > 0)), len(a), len(b))
gw, gm = G(Fw), G(Fm)
GL = json.loads(Path("casting/scene2a-locked.json").read_text(encoding="utf-8"))["lines"]
gf = [l["file"] for l in GL if l["voice"] == "G"] + list(json.loads(Path("casting/ghost-scene-voice.json").read_text(encoding="utf-8"))["reference_takes"].values())
gg = G([feat(*rd(p)) for p in gf])
WHO = lambda f: max((("M", gm.score(f)), ("W", gw.score(f)), ("G", gg.score(f))), key=lambda q: q[1])[0]
for d in map(Path, sys.argv[1:]):
    man = json.loads((d / "manifest.json").read_text(encoding="utf-8")); who = json.loads((d / "who.json").read_text(encoding="utf-8")); res = {}
    for k in man["takes"]:
        x, sr = rd(d / k["file"]); w = [(q, s) for s in who[k["file"]]["asr"]["segments"] for q in W(s["text"])]; c = 0; res[k["file"]] = []
        print(d.name, k["file"])
        # align script words to ASR words by matching, not counting: the ASR may split or join words ('anteroom' -> 'anti room')
        sw = [(i, q) for i, (n, t) in enumerate(man["turns"]) for q in W(t)]; owner = [None] * len(w)
        sm = difflib.SequenceMatcher(None, [q for _, q in sw], [q for q, _ in w], autojunk=False)
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            for j in range(j1, j2): owner[j] = sw[min(i1 + (j - j1) * max(i2 - i1, 1) // max(j2 - j1, 1), len(sw) - 1)][0] if i2 > i1 else None
        for ti, (n, t) in enumerate(man["turns"]):
            S = [s for (_, s), o in zip(w, owner) if o == ti]
            if not S: continue
            f = feat(x[int(S[0]["start"] * sr):int(S[-1]["end"] * sr)], sr); v = round(float(gm.score(f) - gw.score(f)), 2)
            heard = WHO(f) if n == "G" else ("M" if v > 0 else "W")   # Man/Woman lines: the two-voice check; the Ghost model only for Ghost lines
            res[k["file"]].append({"want": n, "t": [S[0]["start"], S[-1]["end"]], "score": v, "heard": heard}); print("  ", n, "%6.2f" % v, heard, "OK " if heard == n else "SWAP?", t.split("] ", 1)[-1][:32], S[0]["start"], S[-1]["end"])
    (d / "who-voice.json").write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
