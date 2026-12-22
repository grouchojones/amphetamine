"""Render pass, rebuilt (director 2026-12-18): "Revert all per-line gain changes in every episode... Rebuild the masters from the
original assemblies with exactly three changes: 1. the take 5 splice in the closing line; 2. the credits-region gain-down, as already
measured; 3. one gain per episode to -16 LUFS integrated, -1.0 dBTP ceiling. Nothing else touches the mix."
So: no per-line gain, no limiter. Sources are the original masters (E2: close-e = close-c + two splices: the closing line, and the murmured 'city at night' 2026-12-18). Credits gain: the value
measured in takes/2026-12-18-render-pass-masters/loudness.json, applied from the theme's entry to the end with the same 0.5 s ramp.
Whole-file gain = min(-16 - I, -1.0 - TP), so the ceiling is never crossed by gain; an episode whose peaks don't allow -16 is left below
it and reported. 16-bit; ffmpeg ebur128=peak=true throughout; raw summaries in raw/. Then each output is checked against its original:
out - (orig x gain curve) must be quantisation noise only, and for E2 close-d - close-c must be zero outside the splice.
    python takes/2026-12-18-render-pass-masters-b/build/masters.py
"""
import json, re, subprocess, hashlib, numpy as np, soundfile as sf
O = "takes/2026-12-18-render-pass-masters-b"; sr = 44100; TARGET, CEIL = -16.0, -1.0
H = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
CG = json.load(open("takes/2026-12-18-render-pass-masters/loudness.json"))["episodes"]
EP = {"E1": ("takes/2026-12-05-promo-k/promo.wav", "takes/2026-12-05-promo-k/transcript.srt", None, None),
      "E2": ("takes/2026-12-21-ep1-free-party-b/amphetamine-ep1-master.wav", "takes/2026-12-21-ep1-free-party-b/transcript.srt", 251.1, 254.1),
      "E3": ("takes/2026-12-21-ep2-master-q/amphetamine-ep2-master.wav", "takes/2026-12-21-ep2-master-q/transcript.srt", 161.2768, 164.2768),
      "E4": ("takes/2026-12-21-e4-master-k/amphetamine-e4-master.wav", "takes/2026-12-21-e4-master-k/transcript.srt", 338.2223, 341.2223),
      "E5": ("takes/2026-12-21-e5-assembly-n/e5-assembly.wav", "takes/2026-12-21-e5-assembly-n/transcript.srt", 530.49, 533.49),
      "FULL": ("takes/2026-12-21-omnibus-e/omnibus-assembly.wav", "takes/2026-12-21-omnibus-e/transcript.srt", 1264.72, 1267.72)}   # E5 (2026-12-19): credits gain measured here, not in the old pass
def eb(x, tag):
    p = f"{O}/seg/{tag}.wav"; sf.write(p, x.astype(np.float32), sr, subtype="FLOAT")
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", p, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    raw = r[r.rfind("Summary:"):].strip(); open(f"{O}/raw/{tag}.txt", "w").write(raw + "\n")
    g = lambda k: float(re.search(k + r":\s+(-?[\d.]+|-inf)", raw).group(1)); return {"I": g(r"I"), "LRA": g(r"LRA"), "TP": g(r"Peak")}, raw
def spans(p, cred):
    out = []
    for b in open(p, encoding="utf-8").read().strip().split("\n\n"):
        L = b.strip().split("\n"); a, e = [sum(float(x) * k for x, k in zip(t.strip().replace(",", ".").split(":"), (3600, 60, 1))) for t in L[1].split("-->")]
        if re.match(r"[A-Z]+:", " ".join(L[2:])): out.append((a, e, cred is not None and a >= cred - .5))
    return [(a, e) for a, e, c in out if not c], [(a, e) for a, e, c in out if c]
cut = lambda x, S: np.concatenate([x[int(a * sr):int(e * sr)] for a, e in S])
q16 = lambda y: np.round(np.clip(y, -1, 32767 / 32768) * 32767) / 32767
import os; ONLY = os.environ.get("ONLY")   # e.g. ONLY=E2: redo one episode, keep the others' results
rep = json.load(open(f"{O}/masters.json"))["episodes"] if ONLY else {}
for ep, (src, sp, theme, cred) in EP.items():
    if ONLY and ep not in ONLY.split(","): continue
    x, _ = sf.read(src); dl, cv = spans(sp, cred); curve = np.ones(len(x)); R = {"source": src, "source_sha256": H(src)}
    if theme is not None:
        h = CG[ep]["credits_gain_db"] if ep in CG else round(eb(cut(x, dl), f"{ep}-pre-dialogue")[0]["I"] - eb(cut(x, cv), f"{ep}-pre-credits-voice")[0]["I"], 2); ramp = np.clip((np.arange(len(x)) / sr - (theme - .25)) / .5, 0, 1); curve = 1 + (10 ** (h / 20) - 1) * ramp
        R["credits_gain_db"] = h; R["credits_gain_from_s"] = [round(theme - .25, 2), round(theme + .25, 2)]
    pre, _ = eb(x * curve[:, None], f"{ep}-pre"); gain = min(TARGET - pre["I"], CEIL - .05 - pre["TP"])
    for it in range(8):
        y = q16(x * (curve * 10 ** (gain / 20))[:, None]); m, _ = eb(y, f"{ep}-iter")
        if m["TP"] > CEIL: gain -= m["TP"] - CEIL + .02; continue
        if abs(TARGET - m["I"]) < .05 or gain >= CEIL - .05 - pre["TP"] - 1e-9: break
        gain += min(TARGET - m["I"], CEIL - m["TP"])
    out = f"{O}/{ep}-master.wav"; sf.write(out, y, sr, subtype="PCM_16"); y, _ = sf.read(out)
    # check: the output is the source times the gain curve, nothing else
    sm = json.load(open(src.rsplit("/", 1)[0] + "/manifest.json")) if ep == "E3" else None
    if sm and "changed_span_s" in sm: R["splice_vs_master_o"] = {"source_changed_span_s": sm["changed_span_s"], "line": "I remember I have an injury.", "db": -1.0}
    G = curve * 10 ** (gain / 20); res = y - x * G[:, None]; lsb = 1 / 32767
    R.update(out=out, out_sha256=H(out), whole_gain_db=round(gain, 3), peak_limited=bool(gain < TARGET - pre["I"] - .05),
             check_max_abs_residual_lsb=round(float(np.abs(res).max() / lsb), 3), check_rms_residual_dbfs=round(float(10 * np.log10((res ** 2).mean() + 1e-30)), 1))
    txt = [f"#### {ep}  {out}"]
    for lab, seg in [("whole", y)] + ([(f"programme 0-{theme:.2f}", y[:int(theme * sr)]), (f"credits {cred:.2f}-end", y[int(cred * sr):])] if cred else []) + [("dialogue-gated programme", cut(y, dl))] + ([("credits voice lines (music under)", cut(y, cv))] if cv else []):
        v, raw = eb(seg, f"{ep}-after-{re.sub(r'[^a-z0-9]+', '-', lab.lower()).strip('-')}"); R[lab] = v; txt.append(f"--- {lab}\n{raw}")
    if cv: R["credits_voice_minus_dialogue_lu"] = round(R["credits voice lines (music under)"]["I"] - R["dialogue-gated programme"]["I"], 1)
    rep[ep] = R; open(f"{O}/raw/{ep}-after.txt", "w", encoding="utf-8").write("\n\n".join(txt) + "\n")
    print(ep, {k: v for k, v in R.items() if k not in ("source", "source_sha256", "out_sha256", "out")})
# E2's splices: close-e differs from close-c only inside the two spliced lines
if not ONLY or "E2" in ONLY.split(","):
  a, _ = sf.read("takes/2026-12-16-ep1-close-c/amphetamine-ep1-master.wav"); b, _ = sf.read(EP["E2"][0]); d = np.flatnonzero(np.abs(a - b).max(1) > 0); br = np.flatnonzero(np.diff(d) > sr) 
  runs = [(d[i], d[j]) for i, j in zip(np.r_[0, br + 1], np.r_[br, len(d) - 1])]
  rep["E2"]["splice_vs_close_c"] = {"same_length": len(a) == len(b), "differs_s": [[round(i / sr, 3), round((j + 1) / sr, 3)] for i, j in runs], "samples_differing": int(len(d))}
  print("E2 splice:", rep["E2"]["splice_vs_close_c"])
D = json.load(open(f"{O}/masters.json")).get("decisions", {}) if os.path.exists(f"{O}/masters.json") else {}
D["2026-12-18 E3 injury"] = "director: 'i remember i have an injury' a touch too loud -> scene 2d cue level -1 dB; E3 rebuilt from master-p (master-o + that line)"
D["2026-12-21 notes"] = "director's notes 2026-12-21 (nine): E2 ghost-lift (the quote and the soliloquy +1.5 dB on the Ghost's own stems, an explicit exception to the no-per-line-gain rule); E3 master-q (captain Jack cut, Who are you gap closed, half a beat before the first line); E4 master-k (Kylie Minogue, half a beat before Unlike you); E5 assembly-m (nearly day, places cut, Pink Floyd); FULL omnibus-d"
D["2026-12-21 free party"] = "director: 'A room, above a free party. 1998.' (illegal dropped), room-free-party-b take 1; E2 ep1-free-party-b = ghost-lift with the line swapped at the same gain. The bed tick at 1:50.34, newly exposed after 1998, left in by the director's call"
D["2026-12-21 acks one pass"] = "director: re-record the acknowledgements in one go to get the same voice, one pass, no variations; ack-m-onepass t01 -> acks-i (\"i love that. it's authentic.\"); E5 assembly-n, FULL omnibus-e (also the free-party line) - the full play for narrow sharing"
D["2026-12-18 E2 city"] = "director: 'the city, at night' too dramatic -> murmured S2-SOL-M-t02 (pick 1); E2 rebuilt from close-e"
json.dump({"decisions": D, "tool": f"{O}/build/masters.py", "tool_sha256": H(__file__), "targets": {"integrated_lufs": TARGET, "true_peak_dbtp": CEIL}, "episodes": rep}, open(f"{O}/masters.json", "w"), indent=1)
