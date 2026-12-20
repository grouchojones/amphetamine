"""Publish the director's finals (takes/2026-12-18-render-pass-masters-b): 192k MP3s, and transcripts timed from Fish ASR of
each final master (E2-E4, via pipeline/ep_transcript.py). E1 is the promo at a static gain (-1.8 dB, same samples count),
so its transcript is promo-k's, copied. The masters themselves are not re-rendered or copied here.
    python takes/2026-12-19-finals-publish/build/finals.py
"""
import hashlib, json, shutil, subprocess, sys, datetime
from pathlib import Path
import requests, soundfile as sf
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT / "pipeline"))
from generate import API, api_key, asr_bytes
RUN = ROOT / "takes/2026-12-19-finals-publish"; SRC = ROOT / "takes/2026-12-18-render-pass-masters-b"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
rel = lambda p: Path(p).resolve().relative_to(ROOT).as_posix()
EPS = {"E1": {"title": "Amphetamine - E1 (promo)", "transcript_from": "takes/2026-12-05-promo-k", "source": "takes/2026-12-05-promo-k/promo.wav"},
       "E2": {"title": "Amphetamine - Episode 1", "spec": "direction/ep1-transcript.json"},
       "E3": {"title": "Amphetamine - Episode 2", "spec": "direction/ep2-transcript.json"},
       "E4": {"title": "Amphetamine - E4", "spec": "direction/e4-transcript.json"}}
ASR = {"endpoint": f"POST {API}/v1/asr", "model": "transcribe-1-pro", "params": {"language": "en", "ignore_timestamps": "false", "diarize": "false"}}
man = {"run": rel(RUN), "date": datetime.date.today().isoformat(), "tool": rel(__file__), "tool_sha256": sha(__file__),
       "purpose": "director: 'these are the finals' - MP3s and new transcripts for the shelf", "masters_from": rel(SRC),
       "mp3": "ffmpeg libmp3lame 192k, tags title/artist=Groucho Jones/album=Amphetamine", "asr": ASR, "episodes": {}}
key = api_key()
for ep, c in EPS.items():
    W = SRC / f"{ep}-master.wav"; d = RUN / ep; d.mkdir(exist_ok=True); e = {"master": rel(W), "master_sha256": sha(W)}
    if "spec" in c:
        r = requests.post(f"{API}/v1/asr", data=ASR["params"], timeout=600, files={"audio": (W.name, asr_bytes(W), "audio/wav")},
                          headers={"Authorization": f"Bearer {key}", "model": ASR["model"], "User-Agent": "python-client"})
        if r.status_code != 200: sys.exit(f"{ep}: {r.status_code} {r.text[:300]}")
        (d / "asr.json").write_text(json.dumps({**ASR, "results": {W.name: r.json()}}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        subprocess.run([sys.executable, str(ROOT / "pipeline/ep_transcript.py"), str(ROOT / c["spec"]), str(d), str(d / "asr.json")], check=True, stdout=subprocess.DEVNULL)
        e.update(transcript_spec=c["spec"], transcript_timing="Fish ASR of this master", asr_request_id=r.json().get("request_id"))
    else:
        a, b = sf.info(str(W)), sf.info(str(ROOT / c["source"]))
        assert a.frames == b.frames and a.samplerate == b.samplerate, "E1 is not the promo's timeline"
        for f in ("transcript.srt", "transcript.txt"): shutil.copyfile(ROOT / c["transcript_from"] / f, d / f)
        e.update(transcript_from=c["transcript_from"], transcript_timing=f"copied: master is the promo at a static gain, same {a.frames} frames")
    mp = RUN / f"{ep}.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(W), "-c:a", "libmp3lame", "-b:a", "192k", "-metadata", f"title={c['title']}",
                    "-metadata", "artist=Groucho Jones", "-metadata", "album=Amphetamine", str(mp)], check=True)
    e.update(mp3=rel(mp), mp3_sha256=sha(mp), srt=rel(d / "transcript.srt"), srt_sha256=sha(d / "transcript.srt"), txt=rel(d / "transcript.txt"))
    man["episodes"][ep] = e; print(ep, "done")
(RUN / "manifest.json").write_text(json.dumps(man, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
