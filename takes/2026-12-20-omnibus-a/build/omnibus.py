"""The full play (omnibus), first assembly, 2026-12-20. Director: "do u want to start the full play now? i am interested in the
transitions between episodes" / "yes please" / "the dry audio of ep2 is superior. lets keep it."
Source: the continuous play takes/2026-12-20-v5-stitch-x30 (the audit takes/2026-12-20-omnibus-audit found E3, E4, E5 identical to
it, and E2 identical except the theme statement at 1:20). Edits, gains and fades only; nothing recorded:
  1. E2's dry cut, at the same place: play 75.8-107.6 removed (measured against E2: the play's statement is 2 s longer than the retrofit's), 0.4 s quarter-sine crossfade
     in wind, exactly as takes/2026-12-16-ep1-dry.
  2. Seamless between episodes: no episode openings or endings inside the play.
  3. The end: E5's recipe exactly (takes/2026-12-20-e5-assembly-k): theme in 2.0 s after the last acknowledgement under the
     wind, the Woman's credits, the lift, the 10 s fade.
  4. 1 s of silence at the start. Body gain x0.914 x -0.6 dB as E5; loudness afterwards by the render-pass rule.
    python takes/2026-12-20-omnibus-a/build/omnibus.py
"""
import json, hashlib, numpy as np, soundfile as sf, pyloudnorm as pl
from scipy.signal import resample_poly
SR=44100; n=lambda t:int(round(t*SR)); G=10**(-.6/20); BODY=0.914
sha=lambda p:hashlib.sha256(open(p,"rb").read()).hexdigest()
O="takes/2026-12-20-omnibus-a"
X="takes/2026-12-20-v5-stitch-x30/continuous.wav"
REP="takes/2026-12-15-ep1-end-title-music/Gas Stop, Prom Night [2316851213] beep-repaired.wav"; assert sha(REP).startswith("f54918a7")
CF="takes/2026-12-16-ep2-credits-mix/ep2-credits.wav"; assert sha(CF)==json.load(open("takes/2026-12-16-ep2-credits-mix/manifest.json"))["output_sha256"]
esin=lambda m:.5-.5*np.cos(np.linspace(0,np.pi,m)); qs=lambda m:np.sin(np.linspace(0,np.pi/2,m))
x,_=sf.read(X); cred,_=sf.read(CF); rp,_=sf.read(REP)
# 1. the dry cut (E2 77.2 with its 1 s lead -> play 76.2; the far edge measured: E2 after the join = play - 30.4, so play 107.6)
A,B,XF=76.2,107.6,0.4; a=x[:n(A)]; b=x[n(B)-n(XF):]; k=n(XF)
play=np.concatenate([a[:-k],a[-k:]*qs(k)[::-1][:,None]+b[:k]*qs(k)[:,None],b[k:]]); CUT=(len(x)-len(play))/SR
P=lambda t:t-CUT if t>B else t      # play time -> cut time
acks_at=(sf.info("takes/2026-12-20-v5-stitch-w29/continuous.wav").frames-n(3.0))/SR; am=json.load(open("takes/2026-12-20-acks-f/manifest.json")); g=am["placed"][-1]; ack_end=P(acks_at+g["at_s"]+g["len_s"])
body=play*BODY
END=10**(-3.06/20); AIR,VOICE_IN,ENTRY,BREATH,DIP,FADE_IN,RISE,TAIL=2.0,3.0,2.0,44.6,10**(-8/20),4.5,2.0,10.0
MU_AT=ack_end+AIR; CR_AT=MU_AT+VOICE_IN
kk=np.flatnonzero(np.abs(cred).max(1)>np.abs(cred).max()*.01); last_word=CR_AT+kk[-1]/SR
mu=rp[n(ENTRY):n(BREATH)].copy(); e=np.full(len(mu),DIP); e[:n(FADE_IN)]=DIP*esin(n(FADE_IN))
r=n(last_word+.3-MU_AT); TOP=10**(-4.0/20); e[r:r+n(RISE)]=DIP+(TOP-DIP)*qs(n(RISE)); e[r+n(RISE):]=TOP; e[-n(TAIL):]*=qs(n(TAIL))[::-1]; mu*=e[:,None]
N=max(len(body),n(MU_AT)+len(mu)); y=np.zeros((N,2)); y[:len(body)]+=body*G; y[n(MU_AT):n(MU_AT)+len(mu)]+=mu*G*END; y[n(CR_AT):n(CR_AT)+len(cred)]+=cred*G*END*10**(2/20)
LEAD=1.0; y=np.concatenate([np.zeros((n(LEAD),2)),y]); N=len(y)
W=f"{O}/omnibus-assembly.wav"; sf.write(W,y,SR,subtype="FLOAT")
# chapters: where each episode's audio begins in the play (audit offsets + E2's lead), in this file's time
ch={"E2 - episode 1 (the opening, scene 1, 2a)":0.0,"E3 - episode 2 (2b-2d)":round(P(273.54)+LEAD,2),"E4 - episode 3 (2e-2j)":round(P(433.09)+LEAD,2),
    "E5 - episode 4 (2k-2n, acknowledgements)":round(P(769.5)+LEAD,2)}
m=pl.Meter(SR); tp=lambda v:round(float(20*np.log10(np.abs(resample_poly(v,4,1,axis=0)).max())),2)
cue={"1 s of silence":[0,LEAD],"dry cut join (0.4 s crossfade)":round(A-XF+LEAD,2),"acks: last word ends":round(ack_end+LEAD,2),"theme in (4.5 s esin, -8 dB)":round(MU_AT+LEAD,2),
     "credits":round(CR_AT+LEAD,2),"'Built in Python.' ends":round(last_word+LEAD,2),"theme up (2 s)":round(last_word+.3+LEAD,2),"10 s fade to the breath":[round(MU_AT+LEAD+len(mu)/SR-TAIL,2),round(MU_AT+LEAD+len(mu)/SR,2)],"end":round(N/SR,2)}
R={"run":O.split("/")[-1],"source":X,"source_sha256":sha(X),"dry_cut_play_s":[A-XF,B],"removed_s":round(CUT,3),"music":REP,"credits":CF,"credits_sha256":sha(CF),
   "gains":{"body":"x0.914 x -0.6 dB (as E5)","theme_and_credits":"x -0.6 dB x -3.06 dB, credits +2 dB (as E5)"},"cue_sheet_s":cue,"chapters_s":ch,
   "length_s":round(N/SR,3),"lufs":round(m.integrated_loudness(y),2),"true_peak_dbtp":tp(y),"tool":f"{O}/build/omnibus.py","tool_sha256":sha(__file__),"output_sha256":sha(W)}
json.dump(R,open(f"{O}/manifest.json","w"),indent=2); print(json.dumps(R["cue_sheet_s"]),json.dumps(ch),R["length_s"],R["lufs"],R["true_peak_dbtp"])
