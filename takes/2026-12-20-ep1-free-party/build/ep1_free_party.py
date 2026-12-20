"""E2 (our Ep1) opening line, director 2026-12-20: "A room, above an illegal free party. 1998." (was "A room, in London. 1998."); take
room-free-party t06 (picked from takes/2026-12-20-free-party-audition). The bed sums the soliloquy voice unprocessed and every later stage
is gain only, so the old B7 take (casting-ref-a-b7 B7-t04, trim 0.05-5.78) is found in close-e by cross-correlation (lag checked +-20 ms:
0), its gain fitted by least squares and subtracted (what remains during it sits at the bed's level just before it); the new take is laid
at the same start, loudness-matched to the old one (speech RMS). Nothing else changes.
    python takes/2026-12-20-ep1-free-party/build/ep1_free_party.py"""
import json, hashlib, numpy as np, soundfile as sf
from scipy.signal import fftconvolve
O='takes/2026-12-20-ep1-free-party'; SRC='takes/2026-12-18-ep1-close-e/amphetamine-ep1-master.wav'; OLD='takes/2026-11-30-casting-ref-a-b7/B7-t04.wav'
NEW='takes/2026-12-20-room-free-party/B7-FREE-t06.wav'; sha=lambda p:hashlib.sha256(open(p,'rb').read()).hexdigest()
y,sr=sf.read(SRC); info=sf.info(SRC); mono=lambda x:x.mean(1) if x.ndim>1 else x
o=mono(sf.read(OLD)[0])[int(.05*sr):int(5.78*sr)]; ym=mono(y)
c=fftconvolve(ym[int(80*sr):int(150*sr)],o[::-1],'valid'); k=int(np.argmax(np.abs(c)))+int(80*sr)
seg=ym[k:k+len(o)]; g=float(seg@o/(o@o)); res=seg-g*o
db=lambda x:float(20*np.log10(np.sqrt((x**2).mean())))
z=y.copy(); z[k:k+len(o)]-=g*o[:,None]
s=json.load(open('takes/2026-12-20-room-free-party/asr.json'))['results']['B7-FREE-t06.wav']['segments']
n=mono(sf.read(NEW)[0]); n=n[max(0,int((s[0]['start']-.03)*sr)):]
rms=lambda x:np.sqrt((x[np.abs(x)>.02*np.abs(x).max()]**2).mean()); gn=float(g*rms(o)/rms(n)); z[k:k+len(n)]+=gn*n[:,None]
W=f'{O}/amphetamine-ep1-master.wav'; sf.write(W,z,sr,subtype=info.subtype)
d=np.flatnonzero(np.abs(z-y).max(1)>0)
R={'run':O.split('/')[-1],'source':SRC,'source_sha256':sha(SRC),'old_take':OLD,'old_trim_s':[.05,5.78],'new_take':NEW,'new_take_sha256':sha(NEW),
   'b7_at_s':round(k/sr,4),'old_gain':round(g,5),'new_gain':round(gn,5),'residual_db':round(db(res),1),'bed_before_db':round(db(ym[k-int(1.6*sr):k-int(.1*sr)]),1),
   'changed_span_s':[round(d[0]/sr,3),round((d[-1]+1)/sr,3)],'length_s':round(len(z)/sr,3),'subtype':info.subtype,'output_sha256':sha(W),'tool':f'{O}/build/ep1_free_party.py','tool_sha256':sha(__file__)}
json.dump(R,open(f'{O}/manifest.json','w'),indent=2); print(R)
