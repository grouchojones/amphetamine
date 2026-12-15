"""Episode 1: (1) the beep in the opening theme removed; (2) the end over the theme's opening, placed as Samsara's locked end
(takes from C:/Dev/samsara/takes/2026-12-15-amphetamine-end-pack). The approved master is edited, never re-rendered.

Model of the approved master (takes/2026-12-11-ep1-master-theme-d), measured here:
  the opening theme = source x +3.1 dB x -0.6 dB (master gain), BED from source 2.0 placed at 76.4 s (fit residual = the voices over it);
  from 273 s: master = -0.6 dB x (beat at 273.0 + credits at 282.5 + CURTAIN (source 280.0) from 279.0 x its envelope) + a body tail
  at -61 dB (273-279) and below -75 dB after 279 s. The CURTAIN envelope is fitted per 20 ms and taken out; what is left stays.
Gain and fades only."""
import sys, json, hashlib, numpy as np, soundfile as sf, pyloudnorm as pl
from scipy.signal import resample_poly
O=sys.argv[1]; SR=44100; n=lambda t:int(round(t*SR)); G=10**(-.6/20)
sha=lambda p:hashlib.sha256(open(p,"rb").read()).hexdigest()
MASTER="takes/2026-12-11-ep1-master-theme-d/amphetamine-ep1-master.wav"; SRC="music/Gas Stop, Prom Night [2316851213].wav"
REP="C:/Dev/samsara/takes/2026-12-15-amphetamine-end-pack/music/Gas Stop, Prom Night [2316851213] beep-repaired.wav"
CUR="takes/2026-12-10-theme-regions/CURTAIN.wav"; CRED="takes/2026-12-11-ep1-credits-mix/ep1-credits.wav"; BEAT="takes/2026-12-10-ep1-endings/coda-soft-beat-only.wav"
assert sha(MASTER).startswith("542a293f") and sha(SRC).startswith("8e743c6b") and sha(REP).startswith("f54918a7")
M,_=sf.read(MASTER); th,_=sf.read(SRC); rp,_=sf.read(REP); cu,_=sf.read(CUR); cr,_=sf.read(CRED); bt,_=sf.read(BEAT)
# (1) the beep: the repair's difference, at the opening theme's gain and place
d=rp-th; k=np.flatnonzero(np.abs(d).max(1)>0); a,b=k[0],k[-1]+1
BED_AT,BED_SRC,BED_DB=76.4,2.0,3.1; off=n(BED_AT)-n(BED_SRC)
F=M.copy(); F[a+off:b+off]+=d[a:b]*10**(BED_DB/20)*G
beep_span=[round((a+off)/SR,3),round((b+off)/SR,3)]
# (2) the end: take the CURTAIN out
N=len(F); c=np.zeros((N,2)); L=min(len(cu),N-n(279.0)); c[n(279.0):n(279.0)+L]=cu[:L]
x=np.zeros((N,2)); x[n(273.0):n(273.0)+len(bt)]+=bt; x[n(282.5):n(282.5)+len(cr)]+=cr
r=F/G-x; w=n(.02); env=np.zeros(N)
for i in range(n(279.0),N,w):
    cc=c[i:i+w]; den=(cc*cc).sum(); env[i:i+w]=(r[i:i+w]*cc).sum()/den if den>1e-12 else 0
noC=F-G*c*env[:,None]                       # = the master without the CURTAIN
db=lambda v:round(float(10*np.log10((v**2).mean()+1e-20)),1)
left={f"{p}-{q}":db((noC/G-x)[n(p):n(q)]) for p,q in [(279,283),(283,305),(305,308),(308,323)]}
# the new music: the Samsara end recipe
ENTRY,DIP,FADE_IN,VOICE_IN,RISE,TAIL=2.0,10**(-8/20),4.5,3.0,2.0,10.0
CR_AT=282.5; kk=np.flatnonzero(np.abs(cr).max(1)>np.abs(cr).max()*.01); last_word=CR_AT+kk[-1]/SR
MU_AT=CR_AT-VOICE_IN
esin=lambda m:.5-.5*np.cos(np.linspace(0,np.pi,m)); qs=lambda m:np.sin(np.linspace(0,np.pi/2,m))
OPTS={"A":44.6,"C":119.0}   # breaths: 44.0-44.6 at -25 dB, next phrase at 44.62; Samsara's 119.0 (section change at 119.18). 91.7 dropped: no breath there
meter=pl.Meter(SR); R={}; outs={}
def write(name,y,label):
    y16=np.clip(np.round(y*32767),-32768,32767).astype(np.int16); f=f"{O}/{label}.wav"; sf.write(f,y16,SR,subtype="PCM_16"); return f,y16
def measures(y):
    return {"lufs":round(meter.integrated_loudness(y),2),"true_peak_dbtp":round(float(20*np.log10(np.abs(resample_poly(y,4,1,axis=0)).max())),2),
            "length_s":round(len(y)/SR,3),"final_second_peak_dbfs":round(float(20*np.log10(np.abs(y[-SR:]).max()+1e-12)),1)}
f,_=write("beep",F,"amphetamine-ep1-master-beep-fixed"); R["beep-fixed (current ending)"]={"file":f.split("/")[-1],**measures(F)}; outs["current"]=F
for name,breath in OPTS.items():
    mu=rp[n(ENTRY):n(breath)].copy(); e=np.full(len(mu),DIP); e[:n(FADE_IN)]=DIP*esin(n(FADE_IN))
    rr=n(last_word+.3-MU_AT); e[rr:rr+n(RISE)]=DIP+(1-DIP)*qs(n(RISE)); e[rr+n(RISE):]=1; e[-n(TAIL):]*=qs(n(TAIL))[::-1]; mu*=e[:,None]
    end=n(MU_AT)+len(mu); y=np.zeros((max(N,end),2)); y[:N]=noC; y[n(MU_AT):end]+=G*mu
    y=y[:end] if end>n(last_word+1) else y
    tail_ok=np.abs(y[end:]).max() if len(y)>end else 0
    f,_=write(name,y,f"amphetamine-ep1-master-end-{name}")
    # voice over music, per credit line
    lines=json.load(open("takes/2026-12-11-ep1-credits-mix/manifest.json"))["line_starts_s"]+[len(cr)/SR]
    mus=np.zeros_like(y); mus[n(MU_AT):end]=G*mu; marg=[]
    for s,t in zip(lines[:-1],lines[1:]):
        vs=G*cr[n(s):n(t)]; ms=mus[n(CR_AT+s):n(CR_AT+t)]; marg.append(round(meter.integrated_loudness(vs)-meter.integrated_loudness(ms),1))
    R[name]={"file":f.split("/")[-1],"breath_source_s":breath,"music_in_file_s":[round(MU_AT,2),round(end/SR,2)],"rise_s":round(last_word+.3,2),
             "fade_from_s":round(end/SR-TAIL,2),"tail_after_last_word_s":round(end/SR-last_word,2),"voice_over_music_lu_per_line":marg,**measures(y)}
    outs[name]=y
def clip(y,a,label):
    sf.write(f"{O}/{label}.wav",np.concatenate([np.zeros((SR,2)),y[n(a):]]),SR,subtype="PCM_16")
for name,y in outs.items(): clip(y,268.0,f"listen-end-{name}")    # from just before "Do you feel it too?" (4:29.7)
ab=[beep_span[0]-4.0,beep_span[0]+2.0]
for lab,y in [("1-old",M),("2-new",F)]: sf.write(f"{O}/listen-beep-{lab}.wav",np.concatenate([np.zeros((SR,2)),y[n(ab[0]):n(ab[1])]]),SR,subtype="PCM_16")
json.dump({"run":O.split("/")[-1],"what":"Episode 1: the opening-theme beep removed; two endings over the theme's opening (Samsara's 15 Dec end treatment). Nothing recorded.",
 "director":"that end treatment was successful i want to take it over to the amphetamine project … lets give it option. i can listen. don't worry about bibles - we can always be creative. we can use this to get rid of the beep in its intro too. / we are here and u have the context. let's do it. the opening credits are fine except for the beep",
 "base":MASTER,"base_sha256":sha(MASTER),"pack":"C:/Dev/samsara/takes/2026-12-15-amphetamine-end-pack",
 "beep":{"music_repair":REP,"music_repair_sha256":sha(REP),"source_span_s":[round(a/SR,3),round(b/SR,3)],"master_span_s":beep_span,"gain_db":BED_DB-0.6,
   "identical_elsewhere":bool((np.round(F*32767)[np.r_[0:a+off,b+off:N]]==np.round(M*32767)[np.r_[0:a+off,b+off:N]]).all()),"ab_clip_s":ab},
 "curtain_removal":{"envelope":"fitted per 20 ms against CURTAIN placed at 279.0","what_is_left_db":left},
 "end_recipe":{"music":"beep-repaired source from 2.0 s, entering 3.0 s before the credits at -8 dB (4.5 s esin), up 0.3 s after the last word over 2 s (quarter-sine), 10 s fade (quarter-sine) to the breath",
   "music_level":"native, x -0.6 dB master gain, as CURTAIN was","credits":"unchanged, at 282.5 s","last_word_s":round(last_word,2),"options":OPTS,
   "dropped":{"B 91.7":"a level drop with no breath in it (20 ms scan 91.0-92.3)"}},
 "measures":R},open(f"{O}/manifest.json","w"),indent=2)
print(json.dumps(R,indent=1)); print("beep",beep_span,"left",left)
