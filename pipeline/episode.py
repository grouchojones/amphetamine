"""Cut and master one episode from the keeper.

    python pipeline/episode.py --n 1 --start 0 --end 238.4 --fade 4.0 --title "Episode 1" --label ep1-a

The episode is the keeper from --start to --end; the last --fade seconds fade to nothing (cut at section ends, in the
pause after the last line, so the beat carries on and dies away under nothing). Then mastered as a set:
integrated loudness to --lufs (ITU-R BS.1770, pyloudnorm), true peak held to --tp dBTP by a look-ahead limiter on a
4x-oversampled peak estimate. Written as 24-bit WAV and as MP3 (ffmpeg, CBR) with ID3 tags.

Targets (looked up 2026-12-05; Spotify for Creators publishes no podcast loudness spec of its own): Spotify's ad spec is
-16 LUFS +/-1.5 with true peak <= -2.0 dBTP; -16 LUFS is the common podcast target.
"""
import argparse, datetime, hashlib, json, subprocess
from pathlib import Path
import numpy as np, soundfile as sf, pyloudnorm as pyln
from scipy.signal import resample_poly
from scipy.ndimage import minimum_filter1d, uniform_filter1d

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--source", default="takes/2026-12-05-stitch-r/continuous.wav")
ap.add_argument("--n", type=int, required=True); ap.add_argument("--start", type=float, required=True); ap.add_argument("--end", type=float, required=True)
ap.add_argument("--fade-in", type=float, default=0.0); ap.add_argument("--fade", type=float, default=4.0); ap.add_argument("--silence", type=float, default=1.0)
ap.add_argument("--lufs", type=float, default=-16.0); ap.add_argument("--tp", type=float, default=-2.0)
ap.add_argument("--title", required=True); ap.add_argument("--label", required=True); ap.add_argument("--kbps", type=int, default=192)
a = ap.parse_args()


def true_peak(y):
    return float(np.abs(resample_poly(y, 4, 1, axis=0)).max())


def limit(y, sr, ceiling):
    """Look-ahead limiter: gain from the 4x-oversampled peak envelope, 5 ms look-ahead, 80 ms release."""
    pk = np.abs(resample_poly(y, 4, 1, axis=0)).max(1).reshape(-1, 4).max(1)[:len(y)]
    need = np.minimum(1.0, ceiling / np.maximum(pk, 1e-12))
    la = int(.005 * sr); g = minimum_filter1d(need, 2 * la + 1)
    g = np.minimum(g, uniform_filter1d(g, int(.08 * sr)))          # smooth, never above what the peaks need
    g = minimum_filter1d(g, 2 * la + 1); g = uniform_filter1d(g, la)
    return y * g[:, None], float(g.min())


x, sr = sf.read(ROOT / a.source)
y = x[int(a.start * sr):int(a.end * sr)].copy(); t = np.arange(len(y)) / sr; T = len(y) / sr
env = np.ones(len(y))
if a.fade_in: env *= np.clip(t / a.fade_in, 0, 1)
if a.fade: env *= .5 + .5 * np.cos(np.pi * np.clip((t - (T - a.fade)) / a.fade, 0, 1))
y = np.concatenate([y * env[:, None], np.zeros((int(a.silence * sr), 2))])

meter = pyln.Meter(sr); l0 = meter.integrated_loudness(y)
ceiling = 10 ** (a.tp / 20)
y = y * 10 ** ((a.lufs - l0) / 20)
for _ in range(3):                                   # limit, re-measure, re-gain: converges in two passes
    y, gmin = limit(y, sr, ceiling * .98)
    l1 = meter.integrated_loudness(y); y = y * 10 ** ((a.lufs - l1) / 20)
    if true_peak(y) <= ceiling: break
y = y * min(1.0, ceiling / true_peak(y))
L, TP = meter.integrated_loudness(y), 20 * np.log10(true_peak(y))

d = ROOT / "takes" / f"{datetime.date.today():%Y-%m-%d}-{a.label}"; d.mkdir(exist_ok=False)
stem = f"amphetamine-ep{a.n}"
sf.write(d / f"{stem}.wav", y, sr, subtype="PCM_24")
subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(d / f"{stem}.wav"), "-codec:a", "libmp3lame", "-b:a", f"{a.kbps}k",
                "-metadata", f"title=Amphetamine - {a.title}", "-metadata", "artist=Groucho Jones", "-metadata", "album=Amphetamine",
                "-metadata", f"track={a.n}", "-metadata", "genre=Podcast", "-id3v2_version", "3", str(d / f"{stem}.mp3")], check=True)
H = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
(d / "manifest.json").write_text(json.dumps({"run": d.name, "tool": "pipeline/episode.py", "tool_sha256": H(__file__), "args": vars(a),
    "source_sha256": H(ROOT / a.source), "loudness_in_lufs": round(l0, 2), "loudness_out_lufs": round(L, 2), "true_peak_dbtp": round(TP, 2),
    "limiter_max_reduction_db": round(-20 * np.log10(gmin), 2), "length_s": round(len(y) / sr, 2),
    "files": {f"{stem}.wav": H(d / f"{stem}.wav"), f"{stem}.mp3": H(d / f"{stem}.mp3")}}, indent=2) + "\n", encoding="utf-8")
print(d.name, "length", round(len(y) / sr, 1), "LUFS in", round(l0, 1), "out", round(L, 2), "TP", round(TP, 2), "limiter max", round(-20 * np.log10(gmin), 1), "dB")
