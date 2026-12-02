"""End-of-line pitch movement for single takes: median pitch of the last voiced 0.25 s against the line's median, semitones.
Positive = the line ends up (a question); negative = it falls (a statement).
    python pipeline/rise.py "takes/<glob>/*.wav"
"""
import glob, sys
import numpy as np, soundfile as sf
sr = 44100
def track(x):
    t, f = [], []
    for i in range(0, len(x) - 2048, 441):
        w = x[i:i+2048] - x[i:i+2048].mean()
        if np.sqrt((w ** 2).mean()) < .01: continue
        r = np.fft.irfft(np.abs(np.fft.rfft(w * np.hanning(2048), 4096)) ** 2)[:2048]; p = sr // 350 + int(np.argmax(r[sr//350:sr//60]))
        if r[p] > .45 * r[0]: t.append(i / sr); f.append(sr / p)
    return np.array(t), np.array(f)
def rise(path):
    x, _ = sf.read(path); x = x if x.ndim == 1 else x.mean(1); t, f = track(x)
    if len(f) < 6: return None, len(f)
    end = f[t > t[-1] - .25]; return round(float(12 * np.log2(np.median(end) / np.median(f))), 1), len(f)
if __name__ == "__main__":
    for pat in sys.argv[1:]:
        for p in sorted(glob.glob(pat)): print(p.replace("\\", "/"), *rise(p))
