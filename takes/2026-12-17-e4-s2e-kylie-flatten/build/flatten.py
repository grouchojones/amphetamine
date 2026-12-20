"""Flatten the final lift of the Man's dry 'Kylie fucking Minogue?' (S2E-KFM2-t06), director 2026-12-17: 'no challenging lift... let's flatten 6 and see'.
Praat PSOLA (parselmouth): inside 'Minogue' every pitch point above the word's opening pitch is pulled towards it in log pitch, so a
+5 semitone rise becomes +R. Nothing else in the take is touched.
    python takes/2026-12-17-e4-s2e-kylie-flatten/build/flatten.py
"""
import json, hashlib, numpy as np, parselmouth, soundfile as sf
from parselmouth.praat import call
O = "takes/2026-12-17-e4-s2e-kylie-flatten"; SRC = "takes/2026-12-17-e4-s2e-kylie-dry/S2E-KFM2-t06.wav"
w = [s for s in json.load(open("takes/2026-12-17-e4-s2e-kylie-dry/asr.json"))["results"]["S2E-KFM2-t06.wav"]["segments"] if "minogue" in s["text"].lower()][0]
t0, t1 = w["start"], w["end"] + .15
x_, sr_ = sf.read(SRC); snd = parselmouth.Sound(x_, sampling_frequency=sr_);   # Fish WAV headers carry a placeholder length that Praat trusts: read with soundfile
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest(); out = {}
def contour(s):
    p = s.to_pitch(time_step=.01, pitch_floor=70, pitch_ceiling=350); return [(t, p.get_value_at_time(t)) for t in np.arange(t0, t1, .01) if not np.isnan(p.get_value_at_time(t))]
c = contour(snd); base = float(np.median([f for _, f in c[:max(3, len(c) // 3)]])); top = max(f for _, f in c); rise = 12 * np.log2(top / base)
for R in (2.0, 1.0):
    k = R / rise
    m = call(snd, "To Manipulation", .01, 70, 350); pt = call(m, "Extract pitch tier")
    for i in range(call(pt, "Get number of points"), 0, -1):
        t = call(pt, "Get time from index", i); f = call(pt, "Get value at index", i)
        if t0 <= t <= t1 and f > base: call(pt, "Remove point", i); call(pt, "Add point", t, base * (f / base) ** k)
    call([pt, m], "Replace pitch tier"); y = call(m, "Get resynthesis (overlap-add)")
    f = f"{O}/S2E-KFM2-t06-lift-{R:g}st.wav"; sf.write(f, y.values.T if y.values.shape[0] > 1 else y.values[0], int(y.sampling_frequency), subtype="PCM_16"); c2 = contour(y)
    out[f.split("/")[-1]] = {"target_rise_st": R, "measured_rise_st": round(12 * np.log2(max(v for _, v in c2) / base), 2), "sha256": sha(f)}
json.dump({"run": O.split("/")[-1], "tool": f"{O}/build/flatten.py", "tool_sha256": sha(__file__), "source": SRC, "source_sha256": sha(SRC), "word_s": [round(t0, 2), round(t1, 2)],
           "base_hz": round(base, 1), "original_rise_st": round(rise, 2), "method": "Praat PSOLA (parselmouth 0.4.7): pitch points above the opening pitch of 'Minogue' scaled in log pitch", "outputs": out}, open(f"{O}/manifest.json", "w"), indent=2)
print(round(rise, 2), out)
