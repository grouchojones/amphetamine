"""E5 assembly n = m on stitch x33 (director 2026-12-21: the acknowledgements re-recorded in one pass, acks-i from ack-m-onepass t01: "i love that. it's authentic."). E5 assembly m = l on stitch x32 (director's notes 2026-12-21: "It's nearly day." S2N-DAY-t04 in 2n (mix-r); acks-h: the places paragraph ends at "where Fabric is now.", then "Meatpacking glitterati. / is from The Fletcher Memorial Home by Pink Floyd." (ack-floyd t04 from "Meatpacking"); E3/E4's notes make the play to 2j exactly 8 beats shorter, so S 769.5 -> 765.629). Assembly l = k on stitch x31 (director 2026-12-20 after the full play: graffiti Nietzsche t02 in 2l, "He's off on one" t07 in 2k, resigned "Ohhh... the magpie swoops" t02 in 2m, acks-g: the places paragraph (ack-places t01) after the Matrix one). Assembly k: E5 assembly e = d on stitch x24 (a beat less before Banquo and before the chuckle; silly t05; acks-e: 1.5 s more before Acknowledgements, Make of that what you will back). Assembly d = c on stitch x23 (2k mix-m: 4.9 s before "London's", director: "one more beat. she is listening"). Assembly c = b on stitch x22 (2k mix-l: 3.4 s before "London's", director: "a full beat ... she's listening to the storm"). Assembly b: assembly a on stitch x21 (director's E5 notes: real thunder; one-voice
'London's...' after a long beat; 'believe'; the chuckle; 'last place open at night'; 'He blasts...' cut, her lines after 'space cadet' re-taken;
beat changes; acks-d: three of the Man's lines and all the Ghost's acknowledgements cut). The theme enters 2.0 s after the last acknowledgement (now the Man's).
Assembly a: Director: "lets start work now on the final episode"; end: "i agree - 1"
(the E2-E4 end: theme in under the wind, the Woman's credits, the capped lift, the 10 s fade).
Body: the full-play stitch with every locked change (takes/2026-12-19-v5-stitch-x20 = w20 + acks-c), from 0.16 s after E4's last word
("Now they're dead." ends 769.34 s in w20, by 2j's voice stem; 2k's buzz at 770.7) with a 0.5 s rise, through 2k-2n, the blackout, bird, coda and the acknowledgements, to its end.
End: E4's recipe and relative levels exactly (theme from source 2.0 s, 4.5 s esin in at -8 dB, credits +2 dB, lift to -4 dB 0.3 s after
'Built in Python.', 10 s fade to the breath), the theme entering 2.0 s after the Ghost's last acknowledgement, under the wind tail.
Gains only; the episode's loudness is set afterwards by the render-pass rule (credits gain-down, one gain, no limiter).
    python takes/2026-12-20-e5-assembly-l/build/e5_assembly.py
"""
import json, hashlib, numpy as np, soundfile as sf, pyloudnorm as pl
from scipy.signal import resample_poly
SR=44100; n=lambda t:int(round(t*SR)); G=10**(-.6/20); BODY=0.914
sha=lambda p:hashlib.sha256(open(p,"rb").read()).hexdigest()
O="takes/2026-12-21-e5-assembly-n"
X="takes/2026-12-21-v5-stitch-x33/continuous.wav"; ACK=json.load(open("takes/2026-12-21-v5-stitch-x33/manifest.json"))
REP="takes/2026-12-15-ep1-end-title-music/Gas Stop, Prom Night [2316851213] beep-repaired.wav"; assert sha(REP).startswith("f54918a7")
CF="takes/2026-12-16-ep2-credits-mix/ep2-credits.wav"; assert sha(CF)==json.load(open("takes/2026-12-16-ep2-credits-mix/manifest.json"))["output_sha256"]
esin=lambda m:.5-.5*np.cos(np.linspace(0,np.pi,m)); qs=lambda m:np.sin(np.linspace(0,np.pi/2,m))
x,_=sf.read(X); cred,_=sf.read(CF); rp,_=sf.read(REP)
S=765.629   # "dead" ends 769.34 in w20 (2j voice stem); 2k buzz at 770.7
acks_at=(sf.info("takes/2026-12-21-v5-stitch-w31/continuous.wav").frames-n(3.0))/SR; am=json.load(open("takes/2026-12-21-acks-i/manifest.json")); g=am["placed"][-1]; ack_end=acks_at+g["at_s"]+g["len_s"]
body=x[n(S):]*BODY; body[:n(.5)]*=qs(n(.5))[:,None]
END=10**(-3.06/20); AIR,VOICE_IN,ENTRY,BREATH,DIP,FADE_IN,RISE,TAIL=2.0,3.0,2.0,44.6,10**(-8/20),4.5,2.0,10.0
MU_AT=ack_end-S+AIR; CR_AT=MU_AT+VOICE_IN
kk=np.flatnonzero(np.abs(cred).max(1)>np.abs(cred).max()*.01); last_word=CR_AT+kk[-1]/SR
mu=rp[n(ENTRY):n(BREATH)].copy(); e=np.full(len(mu),DIP); e[:n(FADE_IN)]=DIP*esin(n(FADE_IN))
r=n(last_word+.3-MU_AT); TOP=10**(-4.0/20); e[r:r+n(RISE)]=DIP+(TOP-DIP)*qs(n(RISE)); e[r+n(RISE):]=TOP; e[-n(TAIL):]*=qs(n(TAIL))[::-1]; mu*=e[:,None]
N=max(len(body),n(MU_AT)+len(mu)); y=np.zeros((N,2)); y[:len(body)]+=body*G; y[n(MU_AT):n(MU_AT)+len(mu)]+=mu*G*END; y[n(CR_AT):n(CR_AT)+len(cred)]+=cred*G*END*10**(2/20)
LEAD=1.0; y=np.concatenate([np.zeros((n(LEAD),2)),y]); N=len(y)
W=f"{O}/e5-assembly.wav"; sf.write(W,y,SR,subtype="FLOAT")
m=pl.Meter(SR); tp=lambda v:round(float(20*np.log10(np.abs(resample_poly(v,4,1,axis=0)).max())),2)
cue={"1 s of silence":[0,LEAD],"beat and buzz in (0.5 s rise)":LEAD,"acks: last word ends":round(ack_end-S+LEAD,2),"theme in (4.5 s esin, -8 dB)":round(MU_AT+LEAD,2),
     "credits":round(CR_AT+LEAD,2),"'Built in Python.' ends":round(last_word+LEAD,2),"theme up (2 s)":round(last_word+.3+LEAD,2),"10 s fade to the breath":[round(MU_AT+LEAD+len(mu)/SR-TAIL,2),round(MU_AT+LEAD+len(mu)/SR,2)],"end":round(N/SR,2)}
R={"run":O.split("/")[-1],"source":X,"source_sha256":sha(X),"source_from_s":S,"music":REP,"credits":CF,"credits_sha256":sha(CF),
   "gains":{"body":"x0.914 x -0.6 dB (as E4)","theme_and_credits":"x -0.6 dB x -3.06 dB, credits +2 dB (as E4)"},"cue_sheet_s":cue,
   "length_s":round(N/SR,3),"lufs":round(m.integrated_loudness(y),2),"true_peak_dbtp":tp(y),"tool":f"{O}/build/e5_assembly.py","tool_sha256":sha(__file__),"output_sha256":sha(W)}
json.dump(R,open(f"{O}/manifest.json","w"),indent=2); print(json.dumps(R["cue_sheet_s"]),R["length_s"],R["lufs"],R["true_peak_dbtp"])
