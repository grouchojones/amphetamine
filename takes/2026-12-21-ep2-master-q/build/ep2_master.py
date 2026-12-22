"""E3 (project Ep2), take q (2026-12-21): the director's notes of 2026-12-21 on E3 (3: "Me and captain Jack here." cut; 4: the gap
between "Who are you." and "She's made for this shit." closed; 7: half a beat less before "What's going on down there?"), made in
the cue lists (2b mix-g, 2c mix-g, 2d mix-k2; 2b-2d exactly 6 beats shorter) and the play restitched to 2j (takes/2026-12-21-e4-stitch-to-2j-k,
base g6, as E4's; 2.0 s later than x19c). Otherwise take o's recipe unchanged (the no-edit check, takes/2026-12-21-chk-e3, matched
master-p within -76 dB). Below, take o's docstring.
Episode 2 (podcast E3), take o (2026-12-17): take n with "Gangsters." 3 dB lower again (director: "still slightly too loud. it can't be louder than Yardies"). Take n: take m with "Gangsters." 2 dB lower (director: "slightly too loud"). Take m: the locked take l with 'Gangsters.' after 'And our boys are Yardies.' (listener via the director; S2B-GANG-t01, the director's pick; a 0.8 s beat), the play restitched (takes/2026-12-17-v5-stitch-x19c). Take l, a trial on listener feedback ('the end credits are a bit flat and quiet. except for the music, which is a bit loud. it is the swell of loudness at the end.'): credits +2 dB; after the last word the music rise to 4 dB under full (-4 dB). Take k: the end (theme and credits) 3.7 dB down (director: 'the music seems to get quite loud, just before the end'): Episode 2's scenes measure -22.3 LUFS against Episode 1's -18.6, so at Episode 1's end gains the theme's last full stretch stood 8.6 dB over the scenes (Episode 1: 4.9). Then the whole episode +2.0 dB (the theme no longer sets the peak; gain only, every balance kept), back to about -19.5 LUFS. Take j: take i with the beat's fall-away finished before 2e's first whisper (director: 'after nothing, before the end credits there is the whisper of a new voice'; 2e's 'I have a feeling...' starts at keeper ~432.0, not 433.08 as assumed since take f). Take i: take h with the more defeated 'Whereof' (S2D-0304Q-t05, the director's pick). Take h: four Ghost lines re-recorded with his plain recipe, picked by the director from takes/2026-12-16-ep2-ghost-audition (party, why, whereof, name); a beat before 'Whereof'. Take g: take e's Ghost restored (take f's one-take side withdrawn: 'he sounds like he has woken up'); her last line a plain refutation, S2D-FACT-t06 ('a bit too emphatic. it sounds like a slur, not a refutation'). Take f: the Ghost's side of 2b-2d as one take, around his 'Nothing.' (the director's reference line); her last line 'Shut up, you know nothing.' with the weight on 'nothing'. Take e: the director's notes on take d (flat 'arrangement', no 'A pill?', downbeat 'Whereof... / How can I know...', 'Who are you.', a soft lift on 'all'). Take d: as take c, with the Ghost's 'Whereof... / How can I know...' as one take (director: a discontinuity between them). Take c: both rounds of the director's 2026-12-16 notes (takes/2026-12-16-v5-stitch-x10c), and 1 s of silence at the start (director: 'a second of silence at the start of each take including masters').
Episode 2 (podcast E3): scenes 2b-2d cut from the keeper, cold open on the doof, then Episode 1's end-A treatment
(takes/2026-12-15-ep1-end-title-music) with the credits' last line now "Built in Python." (director 2026-12-16).
Gains are Episode 1's: body = keeper x 0.914 (v5-ep1 mastering) x -0.6 dB; theme and credits x -0.6 dB. Gain and fades only.
    python takes/2026-12-21-ep2-master-q/build/ep2_master.py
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
k,_=sf.read(KEEP); S,WORD,FADE0,FADE=273.45,430.5762,430.7262,2.0   # 2d at 366.27; 'nothing.' ends 65.21 s into it; the fall-away done at 433.63; 2e's first whisper at ~434.03 (section 433.50 + 0.53)
body=k[n(S):n(FADE0+FADE)]*BODY; body[:n(.5)]*=qs(n(.5))[:,None]; f=n(FADE0-S); body[f:]*=qs(n(FADE))[::-1][:,None]
word_ep=WORD-S; doof_out=len(body)/SR
# --- end: Episode 1's end-A recipe
END=10**(-3.7/20)   # the end against the scenes as in Episode 1
AIR,VOICE_IN,ENTRY,BREATH,DIP,FADE_IN,RISE,TAIL=1.0,3.0,2.0,44.6,10**(-8/20),4.5,2.0,10.0
rp,_=sf.read(REP); MU_AT=doof_out+AIR; CR_AT=MU_AT+VOICE_IN
kk=np.flatnonzero(np.abs(cred).max(1)>np.abs(cred).max()*.01); last_word=CR_AT+kk[-1]/SR
mu=rp[n(ENTRY):n(BREATH)].copy(); e=np.full(len(mu),DIP); e[:n(FADE_IN)]=DIP*esin(n(FADE_IN))
r=n(last_word+.3-MU_AT); TOP=10**(-4.0/20); e[r:r+n(RISE)]=DIP+(TOP-DIP)*qs(n(RISE)); e[r+n(RISE):]=TOP; e[-n(TAIL):]*=qs(n(TAIL))[::-1]; mu*=e[:,None]
N=n(MU_AT)+len(mu); y=np.zeros((N,2)); LEAD=1.0; y[:len(body)]+=body*G; y[n(MU_AT):]+=mu*G*END; y[n(CR_AT):n(CR_AT)+len(cred)]+=cred*G*END*10**(2/20)
m=pl.Meter(SR); tp=lambda v:round(float(20*np.log10(np.abs(resample_poly(v,4,1,axis=0)).max())),2)
y*=10**(2.0/20); y=np.concatenate([np.zeros((n(LEAD),2)),y]); N=len(y); word_ep+=LEAD; doof_out+=LEAD; MU_AT+=LEAD; CR_AT+=LEAD; last_word+=LEAD; FADE0+=LEAD
lufs=round(m.integrated_loudness(y),2)
O="takes/2026-12-21-ep2-master-q"; W=f"{O}/amphetamine-ep2-master.wav"; MP=f"{O}/amphetamine-ep2.mp3"
sf.write(W,y,SR,subtype="PCM_16")
subprocess.run(["ffmpeg","-y","-loglevel","error","-i",W,"-c:a","libmp3lame","-b:a","192k","-metadata","title=Amphetamine - Episode 2","-metadata","artist=Groucho Jones","-metadata","album=Amphetamine",MP],check=True)
# previews: the cold open and the end
for lab,a0,a1 in [("listen-open",0,21),("listen-notes",60,105),("listen-end",word_ep-12,None)]:
    sf.write(f"{O}/{lab}.wav",np.concatenate([np.zeros((SR,2)) if a0>0 else np.zeros((0,2)),y[n(a0):(None if a1 is None else n(a1))]]),SR,subtype="PCM_16")
marg=[]; ls=json.load(open("takes/2026-12-11-ep1-credits-mix/manifest.json"))["line_starts_s"]+[len(cred)/SR]
mus=np.zeros_like(y); mus[n(MU_AT):]=mu*G
for a0,a1 in zip(ls[:-1],ls[1:]): marg.append(round(m.integrated_loudness(cred[n(a0):n(a1)]*G)-m.integrated_loudness(mus[n(CR_AT+a0):n(CR_AT+a1)]),1))
R={"length_s":round(N/SR,3),"lufs":lufs,"true_peak_dbtp":tp(y),"final_second_peak_dbfs":round(float(20*np.log10(np.abs(y[-SR:]).max())),1),
   "cue_sheet_s":{"1 s of silence":[0.0,LEAD],"doof in (0.5 s rise)":LEAD,"'Shut up, you know nothing.' ends":round(word_ep,2),"beat falls away (2.0 s qsin)":[round(FADE0-S,2),round(doof_out,2)],
     "theme in (source 2.0, 4.5 s esin, -8 dB)":round(MU_AT,2),"credits":round(CR_AT,2),"'Built in Python.' ends":round(last_word,2),
     "theme up (2 s)":round(last_word+.3,2),"10 s fade to the breath (source 44.6)":[round(N/SR-TAIL,2),round(N/SR,2)]},
   "voice_over_music_lu_per_credit_line":marg}
json.dump({"run":"2026-12-21-ep2-master-q","what":"Episode 2 (podcast E3), scenes 2b-2d: cold open on the doof; Episode 1's end-A treatment; credits with 'Built in Python.'",
 "director":"i owe a new episode!!! ... we will use the music treatment from the new first episode. / opening: cold open on the doof / credits: 'Built in Python'",
 "source":KEEP,"source_sha256":sha(KEEP),"source_span_s":[S,FADE0+FADE],"keeper_2e_first_word_s":434.03,"notes":"2026-12-16: a beat less before 'Have you taken drugs?'; no uplift on 'party'; stress on 'arrangement'; a beat less before 'Why am I here?', more downbeat. See direction/scene2b/2c/2d-cues.json.",
 "music":REP,"music_sha256":sha(REP),"credits":CF,"credits_sha256":sha(CF),
 "gains":{"body":"x0.914 (v5-ep1 mastering) x -0.6 dB","theme_and_credits":"x -0.6 dB x -3.7 dB (take k: the end against the scenes as in Episode 1)","as":"Episode 1 end-A","whole":"+2.0 dB (take k)"},
 "tool":"takes/2026-12-21-ep2-master-q/build/ep2_master.py","tool_sha256":sha(__file__),
 "outputs":{p.split('/')[-1]:sha(p) for p in [W,MP]},"measures":R},open(f"{O}/manifest.json","w"),indent=2)
print(json.dumps(R,indent=1))
