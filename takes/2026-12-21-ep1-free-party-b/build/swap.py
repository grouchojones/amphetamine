"""E2: 'A room, above a free party. 1998.' (director 2026-12-21, take 1 of room-free-party-b, picked from the in-place reel).
Source: ep1-ghost-lift. The current line (room-free-party B7-FREE-t06, laid from its start at 105.9 s) is found by cross-correlation,
subtracted at its recorded gain (ep1-free-party manifest new_gain); B7-FREE2-t01 is laid from its start at the same place and the same gain
(the reel used the fitted 0.72187, 0.016 dB away). Nothing else changes; checked: outside the line's span the output equals the source."""
import json, hashlib, numpy as np, soundfile as sf
from scipy.signal import fftconvolve
O='takes/2026-12-21-ep1-free-party-b'; SRC='takes/2026-12-21-ep1-ghost-lift/amphetamine-ep1-master.wav'
CUR='takes/2026-12-20-room-free-party/B7-FREE-t06.wav'; NEW='takes/2026-12-21-room-free-party-b/B7-FREE2-t01.wav'
y,sr=sf.read(SRC); info=sf.info(SRC); mono=lambda x: x.mean(1) if x.ndim>1 else x
cur=mono(sf.read(CUR)[0]); new=mono(sf.read(NEW)[0])
ym=mono(y); w=ym[int(90*sr):int(125*sr)]; k=int(np.argmax(np.abs(fftconvolve(w,cur[::-1],'valid'))))+int(90*sr)
g=json.load(open('takes/2026-12-20-ep1-free-party/manifest.json'))['new_gain']; gfit=float((ym[k:k+len(cur)]@cur)/(cur@cur))
z=y.copy(); z[k:k+len(cur)]-=g*cur[:,None]; z[k:k+len(new)]+=g*new[:,None]
d=np.flatnonzero(np.abs(z-y).max(1)>0); span=[round(d[0]/sr,3),round((d[-1]+1)/sr,3)]
assert d[0]>=k and d[-1]<k+max(len(cur),len(new))
sf.write(f'{O}/amphetamine-ep1-master.wav',z,sr,subtype=info.subtype)
sha=hashlib.sha256(open(f'{O}/amphetamine-ep1-master.wav','rb').read()).hexdigest()
print('line at',k/sr,'gain',g,'fit',round(gfit,5),'changed',span,'peak',round(20*np.log10(np.abs(z).max()),2),'sha',sha[:16])
json.dump({'note':__doc__,'source':SRC,'removed':CUR,'laid':NEW,'at_s':k/sr,'gain':g,'changed_span_s':span,'subtype':info.subtype,'sha256':sha},open(f'{O}/manifest.json','w'),indent=1)
