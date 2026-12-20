"""Render pass spec §1.1 / §5 audit (specs/ep1_render_pass_spec.md): measure every episode master with ffmpeg ebur128 (peak=true),
whole file, programme region, credits region, and dialogue-gated programme (all speech; Ghost only), from the transcripts' line spans.
Reads the masters only; writes raw ffmpeg summaries to raw/ and segment WAVs to seg/.
    python takes/2026-12-17-render-pass-audit/build/audit.py
"""
import json, re, subprocess, hashlib, numpy as np, soundfile as sf
O = "takes/2026-12-17-render-pass-audit"
EP = {  # file, transcript, theme in (programme ends), credits start: from each master's own manifest / cue sheet
 "E1 trailer (promo-k)": ("takes/2026-12-05-promo-k/promo.wav", "takes/2026-12-05-promo-k/transcript.srt", None, None),
 "E2 (ep1-close-c)": ("takes/2026-12-16-ep1-close-c/amphetamine-ep1-master.wav", "takes/2026-12-16-ep1-close-c/transcript.srt", 280.5 - 29.4, 283.5 - 29.4),
 "E3 (ep2-master-o)": ("takes/2026-12-17-ep2-master-o/amphetamine-ep2-master.wav", "takes/2026-12-17-ep2-master-o/transcript.srt", 164.18, 167.18),
 "E4 (e4-master-j)": ("takes/2026-12-17-e4-master-j/amphetamine-e4-master.wav", "takes/2026-12-17-e4-master-j/transcript.srt", 339.19, 342.19)}
def ts(s): h, m, r = s.split(":"); return int(h) * 3600 + int(m) * 60 + float(r.replace(",", "."))
def cues(p):
    out = []
    for b in open(p, encoding="utf-8").read().strip().split("\n\n"):
        L = b.strip().split("\n"); a, e = [ts(x.strip()) for x in L[1].split("-->")]; t = " ".join(L[2:])
        m = re.match(r"([A-Z][A-Z ]+):", t); out.append((a, e, m.group(1) if m else None))
    return out
def eb(args, tag):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    raw = r.stderr[r.stderr.rfind("Summary:"):].strip(); open(f"{O}/raw/{tag}.txt", "w").write(raw + "\n")
    g = lambda k: float(re.search(k + r":\s+(-?[\d.]+|-inf)", raw).group(1).replace("-inf", "-inf"))
    return raw, {"I_lufs": g(r"I"), "LRA_lu": g(r"LRA"), "true_peak_dbfs": g(r"Peak")}
def seg(wav, spans, tag):
    x, sr = sf.read(wav); y = np.concatenate([x[int(a * sr):int(e * sr)] for a, e in spans]); p = f"{O}/seg/{tag}.wav"; sf.write(p, y, sr, subtype="PCM_24"); return p
rep = {}; txt = []
for name, (wav, srt, theme, cred) in EP.items():
    tag = name.split()[0]; i = sf.info(wav); C = cues(srt); end = i.duration; R = {"file": wav, "sha256": hashlib.sha256(open(wav, "rb").read()).hexdigest(), "format": f"{i.samplerate} Hz, {i.channels} ch, {i.subtype}", "length_s": round(end, 3)}
    txt.append(f"#### {name}\nfile: {wav}\n{R['format']}, {end:.3f} s\n")
    regions = [("whole", ["-i", wav])]
    if theme is not None:
        regions += [(f"programme 0-{theme:.2f}", ["-t", f"{theme}", "-i", wav]), (f"credits {cred:.2f}-end", ["-ss", f"{cred}", "-i", wav])]
    dl = [(a, e) for a, e, s in C if s and (cred is None or a < cred - .5)]; gh = [(a, e) for a, e, s in C if s == "GHOST" and (cred is None or a < cred - .5)]
    cv = [(a, e) for a, e, s in C if s and cred is not None and a >= cred - .5]
    regions += [(f"dialogue-gated programme ({len(dl)} lines)", ["-i", seg(wav, dl, tag + "-dialogue")])]
    if gh: regions += [(f"dialogue-gated Ghost ({len(gh)} lines)", ["-i", seg(wav, gh, tag + "-ghost")])]
    if cv: regions += [(f"credits voice lines only ({len(cv)} lines, music under)", ["-i", seg(wav, cv, tag + "-credits-voice")])]
    for lab, args in regions:
        raw, v = eb(args, f"{tag}-{re.sub(r'[^a-z0-9]+', '-', lab.lower()).strip('-')}"); R[lab] = v; txt.append(f"--- {lab}\n{raw}\n")
    if theme is not None:
        x, sr = sf.read(wav); m = np.abs(x).max(1) if x.ndim > 1 else np.abs(x); last = 20 * np.log10(m[-sr:].max() + 1e-12); R["final_second_peak_dbfs"] = round(float(last), 1)
        txt.append(f"--- final second of file: sample peak {last:.1f} dBFS (spec §4: ≤ −60)\n")
    rep[name] = R
json.dump({"spec": "specs/ep1_render_pass_spec.md §1.1", "tool": f"{O}/build/audit.py", "measured_with": subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.split("\n")[0], "episodes": rep}, open(f"{O}/audit.json", "w"), indent=1)
open(f"{O}/audit-raw.txt", "w", encoding="utf-8").write("\n".join(txt)); print("\n".join(txt))
