"""E4, take k (2026-12-21): the director's notes of 2026-12-21 on E4 (5: "Kylie fucking Minogue?" becomes "Kylie Minogue?", "fucking" cut
in the edit; 8: half a beat less before "Unlike you, both of you, I live in the physical world."), made in the cue lists (2e mix-l, 2i mix-j2;
2e-2i exactly 2 beats shorter) and restitched with E3's (2b-2d 6 beats shorter): takes/2026-12-21-e4-stitch-to-2j-k. Cut points moved by
those beats (S -2.9032, the end -3.8710). Otherwise take j's recipe unchanged (the no-edit check, takes/2026-12-21-chk-e4, bit-identical).
Below, take j's docstring.
E4 (feed numbering; scenes 2e-2j), take j, 2026-12-17: take i with "Kylie fucking Minogue?" for "Gordon fucking Brown?" (a listener's idea; S2E-KFM2-t06, dry, 1 dB under the line before; director: "he is being existential"). Take i: take h with "Gordon fucking Brown?" for "Tony fucking Blair?" (S2E-GFB-t05; director: "cleverer"). Take h: take g with the pair one notch (1 dB) quieter, -21.7 (director: "3 but just one notch quieter"). Take g: the Ghost's pair in the opener's own whisper recipe, at the opener's level (S2E-0506W-t06, -20.7; director: "the opener is really breathy and close; this sounds like he has moved"; audition 3). Take f: take e with the pair re-recorded with more voice (S2E-0506C-t08; director: "the reality line is a bit too soft. it should be louder and closer like that doesn't follow"; measured, it was as loud but 3 dB breathier). Take e: the locked take d with the Ghost's "Is that so bad? / To escape from reality?" as one take (S2E-0506-t08; director: "not the same voice"). Take d: take c with another half beat off before "Unlike you" (director). Take c: take b with a smooth, natural "straaaange" (S2E-STRA-t01; director: "less like a yodel... we tried too hard") and a beat less before "So Sherlock", "Why did you say he was robbed?" and "Unlike you". Take b: the director's notes on take a: 2f 'some hidden meaning', the Ghost's 'First light, the sky over the rooves, so soon this time of year.', the far bird (blackbird, nearer, version d) with the beat dipping 9 dB around it; 2h 'Come on Banquo', 'What's it like, to be dead?'; 2i 'Unlike you, both of you' a beat sooner, 'all too solid flesh', 'my point', half a beat less before 'You know you're infuriating?'. Take a: Director: "lets start work now on the next episode" / "yes please".
Cold open on the beat (2 s before "I have a feeling I'm not really here."), to "Now they're dead.", then E3's end exactly
(takes/2026-12-17-ep2-master-o): the beat falls away, theme in, the approved credits ("Built in Python."), the capped lift, 10 s fade to the breath.
Source: takes/2026-12-17-e4-stitch-to-2j (the play restitched only up to 2j, identical to the locked play to 2j's end, so 2k's buzz and
thunder, which start 0.6 s after "dead", do not leak into the fall-away). E4's scenes measure 0.64 dB louder than E3's at the same gain,
so the end is set 0.64 dB less far down (-3.06 dB, not -3.7) and the whole episode raised 1.36 dB, not 2.0: the scenes match E3's
loudness and the end plays at exactly E3's level. Gain and fades only.
    python takes/2026-12-21-e4-master-k/build/e4_master.py
"""
import json, hashlib, subprocess, numpy as np, soundfile as sf, pyloudnorm as pl
from scipy.signal import resample_poly
SR=44100; n=lambda t:int(round(t*SR)); G=10**(-.6/20); BODY=0.914
sha=lambda p:hashlib.sha256(open(p,"rb").read()).hexdigest()
KEEP="takes/2026-12-21-e4-stitch-to-2j-k/continuous.wav"; REP="takes/2026-12-15-ep1-end-title-music/Gas Stop, Prom Night [2316851213] beep-repaired.wav"
CRED_OLD="takes/2026-12-11-ep1-credits-mix/ep1-credits.wav"; NEW="takes/2026-12-16-ep2-credits-w3/CREDITS-W3-t03.wav"; NEW_SPAN=(17.04,18.37)
assert sha(REP).startswith("f54918a7")
esin=lambda m:.5-.5*np.cos(np.linspace(0,np.pi,m)); qs=lambda m:np.sin(np.linspace(0,np.pi/2,m))
def edge(y,ms=5):
    k=int(ms/1000*SR); y=y.copy(); y[:k]*=np.linspace(0,1,k)[:,None]; y[-k:]*=np.linspace(1,0,k)[:,None]; return y
rms=lambda y:np.sqrt((y**2).mean())
CF="takes/2026-12-16-ep2-credits-mix/ep2-credits.wav"; assert sha(CF)==json.load(open("takes/2026-12-16-ep2-credits-mix/manifest.json"))["output_sha256"]
cred,_=sf.read(CF)   # the approved credits (director: "credits perfect")
# --- body
k,_=sf.read(KEEP); S,WORD,FADE0,FADE=430.0968,764.172,764.322,2.0   # to-2j-j stitch: 'dead.' ends 765.14 + 6 beats (2e-2i together exactly 6 beats longer)
body=k[n(S):n(FADE0+FADE)]*BODY; body[:n(.5)]*=qs(n(.5))[:,None]; f=n(FADE0-S); body[f:]*=qs(len(body)-f)[::-1][:,None]   # fade fitted to the cut: n() rounding can differ by a sample
word_ep=WORD-S; doof_out=len(body)/SR
# --- end: Episode 1's end-A recipe
END=10**(-3.06/20)   # E3's -3.7 dB less E4's +0.64 dB louder scenes
AIR,VOICE_IN,ENTRY,BREATH,DIP,FADE_IN,RISE,TAIL=1.0,3.0,2.0,44.6,10**(-8/20),4.5,2.0,10.0
rp,_=sf.read(REP); MU_AT=doof_out+AIR; CR_AT=MU_AT+VOICE_IN
kk=np.flatnonzero(np.abs(cred).max(1)>np.abs(cred).max()*.01); last_word=CR_AT+kk[-1]/SR
mu=rp[n(ENTRY):n(BREATH)].copy(); e=np.full(len(mu),DIP); e[:n(FADE_IN)]=DIP*esin(n(FADE_IN))
r=n(last_word+.3-MU_AT); TOP=10**(-4.0/20); e[r:r+n(RISE)]=DIP+(TOP-DIP)*qs(n(RISE)); e[r+n(RISE):]=TOP; e[-n(TAIL):]*=qs(n(TAIL))[::-1]; mu*=e[:,None]
N=n(MU_AT)+len(mu); y=np.zeros((N,2)); LEAD=1.0; y[:len(body)]+=body*G; y[n(MU_AT):]+=mu*G*END; y[n(CR_AT):n(CR_AT)+len(cred)]+=cred*G*END*10**(2/20)
m=pl.Meter(SR); tp=lambda v:round(float(20*np.log10(np.abs(resample_poly(v,4,1,axis=0)).max())),2)
y*=10**(1.36/20); y=np.concatenate([np.zeros((n(LEAD),2)),y]); N=len(y); word_ep+=LEAD; doof_out+=LEAD; MU_AT+=LEAD; CR_AT+=LEAD; last_word+=LEAD; FADE0+=LEAD
lufs=round(m.integrated_loudness(y),2)
O="takes/2026-12-21-e4-master-k"; W=f"{O}/amphetamine-e4-master.wav"; MP=f"{O}/amphetamine-e4.mp3"
sf.write(W,y,SR,subtype="PCM_16")
subprocess.run(["ffmpeg","-y","-loglevel","error","-i",W,"-c:a","libmp3lame","-b:a","192k","-metadata","title=Amphetamine - E4","-metadata","artist=Groucho Jones","-metadata","album=Amphetamine",MP],check=True)
# previews: the cold open and the end
for lab,a0,a1 in [("listen-open",0,21),("listen-end",word_ep-12,None)]:
    sf.write(f"{O}/{lab}.wav",np.concatenate([np.zeros((SR,2)) if a0>0 else np.zeros((0,2)),y[n(a0):(None if a1 is None else n(a1))]]),SR,subtype="PCM_16")
marg=[]; ls=json.load(open("takes/2026-12-11-ep1-credits-mix/manifest.json"))["line_starts_s"]+[len(cred)/SR]
mus=np.zeros_like(y); mus[n(MU_AT):]=mu*G
for a0,a1 in zip(ls[:-1],ls[1:]): marg.append(round(m.integrated_loudness(cred[n(a0):n(a1)]*G)-m.integrated_loudness(mus[n(CR_AT+a0):n(CR_AT+a1)]),1))
R={"length_s":round(N/SR,3),"lufs":lufs,"true_peak_dbtp":tp(y),"final_second_peak_dbfs":round(float(20*np.log10(np.abs(y[-SR:]).max())),1),
   "cue_sheet_s":{"1 s of silence":[0.0,LEAD],"doof in (0.5 s rise)":LEAD,"'Now they're dead.' ends":round(word_ep,2),"beat falls away (2.0 s qsin)":[round(FADE0-S,2),round(doof_out,2)],
     "theme in (source 2.0, 4.5 s esin, -8 dB)":round(MU_AT,2),"credits":round(CR_AT,2),"'Built in Python.' ends":round(last_word,2),
     "theme up (2 s)":round(last_word+.3,2),"10 s fade to the breath (source 44.6)":[round(N/SR-TAIL,2),round(N/SR,2)]},
   "voice_over_music_lu_per_credit_line":marg}
json.dump({"run":"2026-12-21-e4-master-k","what":"E4 (scenes 2e-2j), first cut: cold open on the beat; E3's end treatment at E3's level",
 "director":"lets start work now on the next episode / yes please. exciting",
 "source":KEEP,"source_sha256":sha(KEEP),"source_span_s":[S,FADE0+FADE],"first_word_s":435.0,"notes":"2k (buzz 0.6 s, roll 0.8 s after its start) excluded by stitching only to 2j",
 "music":REP,"music_sha256":sha(REP),"credits":CF,"credits_sha256":sha(CF),
 "gains":{"body":"x0.914 (v5-ep1 mastering) x -0.6 dB","theme_and_credits":"x -0.6 dB x -3.06 dB","as":"E3 (ep2-master-o), against E4's scenes","whole":"+1.36 dB"},
 "tool":"takes/2026-12-21-e4-master-k/build/ep2_master.py","tool_sha256":sha(__file__),
 "outputs":{p.split('/')[-1]:sha(p) for p in [W,MP]},"measures":R},open(f"{O}/manifest.json","w"),indent=2)
print(json.dumps(R,indent=1))
