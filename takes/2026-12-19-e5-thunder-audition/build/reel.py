"""Real thunder for the storm (2k), director: 'the storm still sounds a bit staticky. can we make real thunder? ... a realist,
distant peal of thunder, not bins being rolled on concrete.' Public-domain recordings (Wikimedia Commons, see SOURCES), each peal
cut with 1 s before its onset, low-passed (distance; also takes out the rain), laid where the synthesised roll was (0.8 s) in
2k rendered without roll and boom, and set so its loudest second matches the old roll+boom's loudest second."""
import json, hashlib, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
sr = 44100; R = 'takes/2026-12-19-thunder-sources/raw/'; O = 'takes/2026-12-19-e5-thunder-audition'
H = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
SOURCES = {'Orage.wav': 'File:Orage.ogv', 'Rain_thunder_and_other_noises.wav': 'File:Rain thunder and other noises.ogg',
  'Thunder_and_rain_on_a_v.wav': 'File:Thunder and rain on a v.ogg',
  'Thunderstorm_after_hot_summer_day_17_minutes_02_of_04.wav': 'File:Thunderstorm after hot summer day 17 minutes 02 of 04.ogg',
  'Thunderstorm_after_hot_summer_day_17_minutes_03_of_04.wav': 'File:Thunderstorm after hot summer day 17 minutes 03 of 04.ogg'}
CANDS = [('Orage.wav', 24.9), ('Rain_thunder_and_other_noises.wav', 11.0), ('Rain_thunder_and_other_noises.wav', 144.5),
         ('Thunder_and_rain_on_a_v.wav', 4.4), ('Thunderstorm_after_hot_summer_day_17_minutes_02_of_04.wav', 225.2),
         ('Thunderstorm_after_hot_summer_day_17_minutes_03_of_04.wav', 184.0), ('Thunderstorm_after_hot_summer_day_17_minutes_02_of_04.wav', 96.6),
         ('Thunderstorm_after_hot_summer_day_17_minutes_03_of_04.wav', 78.2)]
LEN, AT, CLIP = 11.0, 0.8, 20.0
base, _ = sf.read('takes/2026-12-19-e5-s2k-nothunder/scene.wav'); old, _ = sf.read('takes/2026-12-05-s2k-mix-h/scene.wav')
th = old[:len(base)] - base                      # the old roll + boom, as mixed
def loud1(x):                                    # loudest 1 s, 0.1 s hop, of the 40-1000 Hz band (what a peal is)
    y = sosfilt(butter(2, (40, 1000), 'band', fs=sr, output='sos'), x.mean(1)) ** 2; h = sr // 10; e = y[:len(y) // h * h].reshape(-1, h).mean(1)
    return 10 * np.log10(np.convolve(e, np.ones(10) / 10, 'valid').max() + 1e-20)
ref = loud1(th[:int(14 * sr)]); print('old roll+boom loudest second', round(ref, 1), 'dB; residual check', round(loud1(th[int(16 * sr):]) - ref, 1), 'dB')
lp = butter(4, 1000, fs=sr, output='sos'); hp = butter(2, 30, 'high', fs=sr, output='sos')
reel = [np.zeros((sr, 2))]; marks = []; out = {}
def add(name, y):
    marks.append((name, round(sum(len(r) for r in reel) / sr, 1))); reel.append(y); reel.append(np.zeros((int(1.5 * sr), 2)))
add('0 current (synth roll + boom)', old[:int(CLIP * sr)])
for k, (f, t0) in enumerate(CANDS, 1):
    x, _ = sf.read(R + f); i0 = int((t0 - 1.0) * sr); x = x[i0:i0 + int(LEN * sr)]
    x = sosfilt(hp, sosfilt(lp, x, axis=0), axis=0); n = len(x); t = np.arange(n) / sr
    x *= (np.clip(t / .5, 0, 1) * np.clip((LEN - t) / 3.0, 0, 1))[:, None]
    g = ref - loud1(x); x *= 10 ** (g / 20)
    y = base[:int(CLIP * sr)].copy(); i = int(AT * sr); y[i:i + n] += x[:len(y) - i]
    sf.write(f'{O}/{k} - {f[:-4][:30]} {t0:.0f}s.wav', y, sr, subtype='PCM_16'); add(f'{k} {f[:-4]} @ {t0} s', y)
    out[k] = {'file': f, 'commons': SOURCES[f], 'from_s': t0 - 1.0, 'len_s': LEN, 'gain_db': round(g, 2)}
r = np.concatenate(reel); pk = np.abs(r).max(); print('reel peak', round(20 * np.log10(pk), 2))
sf.write(f'{O}/reel.wav', r, sr, subtype='PCM_16')
json.dump({'run': 'e5-thunder-audition', 'tool': f'{O}/build/reel.py', 'licence': 'all sources Public domain on Wikimedia Commons',
  'source_sha256': {f: H(R + f) for f in SOURCES}, 'processing': 'low-pass 1 kHz (4th order), high-pass 30 Hz, 0.5 s fade in, 3 s fade out, 11 s',
  'placed_at_s': AT, 'level': 'loudest second (40-1000 Hz) = old roll+boom', 'candidates': out, 'reel_marks': marks}, open(f'{O}/manifest.json', 'w'), indent=2)
for m in marks: print(m)
