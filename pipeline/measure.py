"""Level, timing and pitch of takes. Numbers only; no judgement of performance.
    python pipeline/measure.py takes/<run> [...]
"""
import sys
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly


def pitch(x, sr):
    y = resample_poly(x, 160, sr // 100); sr = 16000
    out, n = [], 640
    for i in range(0, len(y) - n, 160):
        w = (y[i:i + n] - y[i:i + n].mean()) * np.hanning(n)
        if np.sqrt((w ** 2).mean()) < 0.004: continue
        r = np.fft.irfft(np.abs(np.fft.rfft(w, 2048)) ** 2)
        h = np.fft.irfft(np.abs(np.fft.rfft(np.hanning(n), 2048)) ** 2)
        c = (r / np.maximum(h, h[0] * .05))[46:291]; k = int(c.argmax())
        if c[k] > .6 * r[0] / h[0] and 0 < k < len(c) - 1: out.append(sr / (k + 46))
    return np.array(out) if out else np.array([0.])


for d in sys.argv[1:]:
    for p in sorted(Path(d).glob("*.wav")) if Path(d).is_dir() else [Path(d)]:
        x, sr = sf.read(p); n = sr // 50
        db = 20 * np.log10(np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1)) + 1e-7)
        s = np.where(db > np.percentile(db, 95) - 30)[0]; a, b = s[0], s[-1]
        gaps = [(round(float(u) * .02, 2), round(float(v - u - 1) * .02, 2))
                for u, v in zip(s, s[1:]) if v - u > 8]
        f = pitch(x, sr); q = np.percentile(f, [10, 50, 90])
        print(p.name, f"dur {len(x)/sr:.2f} on {a*.02:.2f} off {b*.02:.2f} p95 {np.percentile(db,95):.1f}dB"
              f" peak {20*np.log10(abs(x).max()):.1f} f0 {q[0]:.0f}/{q[1]:.0f}/{q[2]:.0f}Hz pre {db[:a].max() if a else -140:.0f}dB",
              "gaps", gaps if len(gaps) < 20 else len(gaps))
