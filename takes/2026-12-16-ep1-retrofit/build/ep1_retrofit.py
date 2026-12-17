"""Episode 1 retrofit (2026-12-16), from the locked end-A (takes/2026-12-15-ep1-end-title-music), edited, never re-rendered:
  (1) the credits' last line "Built in Python." (was "Written in Python."; director: "written" is ambiguous; retrofit to every episode):
      the old credits taken out exactly (they sit in the master at 282.5 s x -0.6 dB) and Episode 2's credits mix put in;
  (2) the end as Episode 2's locked take l (listener: "the end credits are a bit flat and quiet. except for the music, which is a bit loud.
      it is the swell of loudness at the end."): credits +1.3 dB (Episode 2: +2; Episode 1 is louder, and +1.3 is the most that keeps it at -1 dBTP or under); after the last word the theme rises to 4 dB under full (end-A: full);
  (3) 1 s of silence at the start (director: "a second of silence at the start of each take including masters").
Everything before the end is end-A's audio, sample for sample. Gain and fades only.
    python takes/2026-12-16-ep1-retrofit/build/ep1_retrofit.py takes/2026-12-16-ep1-retrofit
"""
import sys, json, hashlib, subprocess, numpy as np, soundfile as sf, pyloudnorm as pl
from scipy.signal import resample_poly
O=sys.argv[1]; SR=44100; n=lambda t:int(round(t*SR)); G=10**(-.6/20)
sha=lambda p:hashlib.sha256(open(p,"rb").read()).hexdigest()
ENDA="takes/2026-12-15-ep1-end-title-music/amphetamine-ep1-master-end-A.wav"; assert sha(ENDA).startswith("82c0d264")
REP="takes/2026-12-15-ep1-end-title-music/Gas Stop, Prom Night [2316851213] beep-repaired.wav"; assert sha(REP).startswith("f54918a7")
OLDC="takes/2026-12-11-ep1-credits-mix/ep1-credits.wav"; NEWC="takes/2026-12-16-ep2-credits-mix/ep2-credits.wav"
assert sha(NEWC)==json.load(open("takes/2026-12-16-ep2-credits-mix/manifest.json"))["output_sha256"]
Y,_=sf.read(ENDA); rp,_=sf.read(REP); oc,_=sf.read(OLDC); nc,_=sf.read(NEWC)
esin=lambda m:.5-.5*np.cos(np.linspace(0,np.pi,m)); qs=lambda m:np.sin(np.linspace(0,np.pi/2,m))
ENTRY,DIP,FADE_IN,VOICE_IN,RISE,TAIL,BREATH,CR_AT=2.0,10**(-8/20),4.5,3.0,2.0,10.0,44.6,282.5
def music(cred,top):
    kk=np.flatnonzero(np.abs(cred).max(1)>np.abs(cred).max()*.01); lw=CR_AT+kk[-1]/SR; MU=CR_AT-VOICE_IN
    mu=rp[n(ENTRY):n(BREATH)].copy(); e=np.full(len(mu),DIP); e[:n(FADE_IN)]=DIP*esin(n(FADE_IN))
    r=n(lw+.3-MU); e[r:r+n(RISE)]=DIP+(top-DIP)*qs(n(RISE)); e[r+n(RISE):]=top; e[-n(TAIL):]*=qs(n(TAIL))[::-1]; return mu*e[:,None],MU,lw
# take end-A's end out: its music (the recipe, rise to full) and its credits
om,MU,olw=music(oc,1.0); base=Y.copy(); base[n(MU):n(MU)+len(om)]-=G*om; base[n(CR_AT):n(CR_AT)+len(oc)]-=G*oc
db=lambda v:round(float(10*np.log10((v**2).mean()+1e-20)),1)
left={"279-283":db(base[n(279):n(283)]),"283-305":db(base[n(283):n(305)]),"305-end":db(base[n(305):])}
# the new end
UP=10**(1.3/20); TOP=10**(-4/20)
nm,MU2,lw=music(nc,TOP); assert MU2==MU
end=n(MU)+len(nm); y=np.zeros((max(len(base),end),2)); y[:len(base)]=base; y[n(MU):end]+=G*nm; y[n(CR_AT):n(CR_AT)+len(nc)]+=G*UP*nc; y=y[:end]
same=bool((np.round(y[:n(MU)]*32767)==np.round(Y[:n(MU)]*32767)).all())
LEAD=1.0; y=np.concatenate([np.zeros((n(LEAD),2)),y])
W=f"{O}/amphetamine-ep1-master.wav"; MP=f"{O}/amphetamine-ep1.mp3"; sf.write(W,y,SR,subtype="PCM_16")
subprocess.run(["ffmpeg","-y","-loglevel","error","-i",W,"-b:a","192k",MP],check=True)
sf.write(f"{O}/listen-end.wav",np.concatenate([np.zeros((SR,2)),y[n(LEAD+268.0):]]),SR,subtype="PCM_16")
m=pl.Meter(SR); tp=round(float(20*np.log10(np.abs(resample_poly(y,4,1,axis=0)).max())),2)
mx=lambda a,b: round(max(m.integrated_loudness(y[n(t):n(t+3)]) for t in np.arange(a,b-3,.5)),1)
R={"run":O.split("/")[-1],"what":"Episode 1 (podcast E2) retrofit: 'Built in Python.', Episode 2's end balance (take l), 1 s lead",
 "base":ENDA,"base_sha256":sha(ENDA),"old_credits":OLDC,"new_credits":NEWC,"new_credits_sha256":sha(NEWC),"music":REP,
 "old_end_removed_residual_db":left,"identical_to_end_A_before_music_s":[0,round(MU,2)],"identical":same,
 "end":{"credits_at_s":CR_AT+LEAD,"credits_gain":"x -0.6 dB x +1.3 dB","music_in_s":round(MU+LEAD,2),"last_word_s":round(lw+LEAD,2),"rise":"0.3 s after the last word, over 2 s, to -4 dB (end-A: to full)","fade_s":[round(end/SR+LEAD-TAIL,2),round(end/SR+LEAD,2)]},
 "length_s":round(len(y)/SR,3),"lufs":round(m.integrated_loudness(y),2),"true_peak_dbtp":tp,
 "credits_lufs":round(m.integrated_loudness(y[n(CR_AT+LEAD):n(lw+LEAD)]),1),"loudest_3s_after_credits":mx(lw+LEAD,len(y)/SR),
 "output_sha256":sha(W),"mp3_sha256":sha(MP),"tool":f"{O}/build/ep1_retrofit.py","tool_sha256":sha(__file__)}
json.dump(R,open(f"{O}/manifest.json","w"),indent=2); print(json.dumps(R,indent=1))
