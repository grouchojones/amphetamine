"""E5 notes (2026-12-19): new takes heard after the line before them, as it is in the scene now. Each candidate is level-matched
(active RMS) to the line it replaces, dry (no room yet: the room comes with the scene render once picked)."""
import json, glob, numpy as np, soundfile as sf
sr = 44100; O = 'takes/2026-12-19-e5-notes-audition'
def act(x):
    m = x.mean(1) if x.ndim > 1 else x; h = sr // 20; e = (m[:len(m) // h * h].reshape(-1, h) ** 2).mean(1); return np.sqrt(e[e > .1 * e.max()].mean())
def st(x): return np.stack([x, x], 1) if x.ndim == 1 else x
U = [('A London', 'takes/2026-12-19-e5-s2k-mix-j/scene.wav', 0.0, 4.4, ('takes/2026-12-04-s2k-x/X-t06.wav', .04, 3.22), 'takes/2026-12-19-e5-s2k-w-london'),
     ('B believe', 'takes/2026-12-05-s2l-mix-d/scene.wav', 80.18, 88.98, ('takes/2026-12-05-s2l-h07/S2L-07-t07.wav', 0, 3.7), 'takes/2026-12-19-e5-s2l-g-believe'),
     ('C chuckle', 'takes/2026-12-05-s2l-mix-d/scene.wav', 96.4, None, ('takes/2026-12-05-s2m-m1/S2M-M1-t05.wav', 0, 3.78), 'takes/2026-12-19-e5-s2m-m-chuckle'),
     ('D last place', 'takes/2026-12-05-s2m-mix-b/scene.wav', 26.61, 35.66, ('takes/2026-12-05-s2m-w2/S2M-W2-t06.wav', 0, 4.72), 'takes/2026-12-19-e5-s2m-w-lastplace'),
     ('E nothing', 'takes/2026-12-05-s2m-mix-b/scene.wav', 94.23, None, ('takes/2026-12-10-v5-s2n-w-open-sad/SIDE-W-OPEN-SAD-t01.wav', 11.52, 16.72), 'takes/2026-12-19-e5-s2n-w-nothing')]
reel = [np.zeros((sr, 2))]; marks = []; pos = lambda: round(sum(len(r) for r in reel) / sr, 1)
for name, scene, c0, c1, (of, o0, o1), d in U:
    s, _ = sf.read(scene); ctx = s[int(c0 * sr): int(c1 * sr) if c1 else len(s)]
    old, _ = sf.read(of); old = st(old)[int(o0 * sr):int(o1 * sr)]
    seg = s[int((c1 or 0) * sr):int(((c1 or 0) + o1 - o0) * sr)] if c1 else None
    k = act(seg) / act(old) if c1 else act(ctx[-int(4 * sr):]) / act(old)   # the scene's level for this line (or the line before)
    for f in sorted(glob.glob(f'{d}/*-t*.wav')):
        x, _ = sf.read(f); x = st(x) * k * act(old) / act(st(x))
        marks.append((f'{name} {f[-6:-4]}', pos())); reel += [ctx, np.zeros((int(.5 * sr), 2)) if not c1 else np.zeros((0, 2)), x, np.zeros((int(2 * sr), 2))]
r = np.concatenate(reel); r *= min(1, .9 / np.abs(r).max()); sf.write(f'{O}/reel.wav', r, sr, subtype='PCM_16')
json.dump({'tool': f'{O}/build/reel.py', 'marks': marks}, open(f'{O}/manifest.json', 'w'), indent=1)
for m in marks: print(f'{m[0]:16s} {int(m[1]//60)}:{m[1]%60:04.1f}')
