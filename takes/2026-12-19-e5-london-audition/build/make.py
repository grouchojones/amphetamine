"""A: 'Where is that storm? Why isn't it here? [long beat] London's such an old girl...' in one voice (director: the two parts
sounded like different voices; 'a long beat before London's such an old girl. pensive, quieter still'). Each take of
e5-s2k-w-london-b as rows 3-4 of 2k: two turns of one take, one gain (so her drop in level is kept), set so the first turn
matches the old first turn; 1.9 s from the end of 'here' to 'London's' (was ~0.9)."""
import json, sys, subprocess, numpy as np, soundfile as sf
sr = 44100; O = 'takes/2026-12-19-e5-london-audition'; R = 'takes/2026-12-19-e5-s2k-w-london-b'
A = json.load(open(f'{R}/asr.json'))['results']
def rd(p): x, _ = sf.read(p); return x if x.ndim == 1 else x.mean(1)
def act(y):   # scene2a's
    e = np.sqrt((y[:len(y) // 441 * 441].reshape(-1, 441) ** 2).mean(1)); e = e[e > .2 * np.percentile(e, 95)]; return np.sqrt((e ** 2).mean())
d = json.load(open('direction/scene2k-cues.json', encoding='utf-8')); L = d['levels']['X']
old = rd('takes/2026-12-04-s2k-x/X-t06.wav'); old_turn = old[int(.04 * sr):int(3.22 * sr)] * 10 ** (L / 20) / act(old)
assert d['cues'][3][2][0][:3] == ['W', 0.04, 3.22] and d['cues'][4][2][0][0] == 'W'
GAP = 1.9; out = {}
for t in range(1, 9):
    f = f'S2K-W-LON2-t{t:02d}.wav'; w = A[f]['segments']; x = rd(f'{R}/{f}')
    here = [s for s in w if s['text'].strip(' ?.,').lower() == 'here'][0]; lon = [s for s in w if "London" in s['text']][0]
    a = here['end'] + .1; b = max(lon['start'] - .08, a); end = len(x) / sr
    turn1 = x[:int(a * sr)] * 10 ** (L / 20) / act(x); gdb = 20 * np.log10(act(old_turn) / act(turn1))
    gap = GAP - (a - here['end']) - (lon['start'] - b)
    c = json.loads(json.dumps(d)); c['cues'][3:5] = [["X", f'{R}/{f}', [["W", 0.0, round(a, 3), {"gain_db": round(float(gdb), 2)}], ["W", round(b, 3), round(end, 3), {"gain_db": round(float(gdb), 2), "gap_before": round(float(gap), 3)}]], d['cues'][4][3]]]
    p = f'{O}/build/2k-cues-{t}.json'; json.dump(c, open(p, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    lv = 20 * np.log10(act(x[int(b * sr):]) / act(x[:int(a * sr)]))
    out[t] = {'file': f, 'cut_s': [round(a, 3), round(b, 3)], 'gain_db': round(float(gdb), 2), 'london_vs_first_part_db': round(float(lv), 1)}
    print(t, out[t])
json.dump({'note': __doc__, 'takes': out}, open(f'{O}/manifest.json', 'w'), indent=1)
