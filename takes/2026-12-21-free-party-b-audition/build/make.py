"""'A room, above a free party. 1998. Enter a girl from stage left.' (director 2026-12-21, replacing 'an illegal free party').
Audition in place in the current E2 (ep1-ghost-lift): the line now in it (room-free-party B7-FREE-t06, laid from its start) is found by
cross-correlation, its gain fitted by least squares and subtracted; each new take (room-free-party-b t01-t08) is laid at the same start
at the same gain as t06 (both takes come out of Fish at the same level recipe), so only the performance differs. Also reports the
residual after subtraction around 'after 1998' (the director's click, ~1:50)."""
import json, numpy as np, soundfile as sf
from scipy.signal import fftconvolve
O='takes/2026-12-21-free-party-b-audition'; M='takes/2026-12-21-ep1-ghost-lift/amphetamine-ep1-master.wav'
NEW='takes/2026-12-21-room-free-party-b'
y,sr=sf.read(M); mono=lambda x: x.mean(1) if x.ndim>1 else x
cur,s2=sf.read('takes/2026-12-20-room-free-party/B7-FREE-t06.wav'); assert s2==sr; cur=mono(cur)
ym=mono(y); win=ym[int(90*sr):int(125*sr)]; c=fftconvolve(win,cur[::-1],'valid')
k=int(np.argmax(np.abs(c)))+int(90*sr); Y=y[k:k+len(cur)]
g=float((Y.mean(1)@cur)/(cur@cur)); z=y.copy(); z[k:k+len(cur)]-=g*cur[:,None]
red=10*np.log10(((Y-g*cur[:,None])**2).sum()/(Y**2).sum())
print('current B7 at',round(k/sr,3),'s gain',round(g,5),'residual',round(red,1),'dB')
# click hunt: biggest sample-to-sample jumps 0.0-1.5 s after '1998' ends, in the mix and in the bed alone
w0=k+int(4.3*sr); w1=k+int(5.8*sr)
for name,x in (('mix',ym),('bed',mono(z))):
    d=np.abs(np.diff(x[w0:w1])); i=np.argsort(d)[-3:][::-1]
    print(name,'top jumps', [(round((w0+j)/sr,4),round(float(d[j]),4)) for j in i])
d=np.abs(np.diff(cur)); i=np.argsort(d)[-3:][::-1]; print('take t06 top jumps',[(round(j/sr,4),round(float(d[j]),4)) for j in i])
out=[np.zeros((sr,2))]; marks=[]; A,B=k-int(7*sr),k+int(14*sr)
def clip(x):
    x=x[A:B].copy(); q=int(.05*sr); x[:q]*=np.linspace(0,1,q)[:,None]; x[-q:]*=np.linspace(1,0,q)[:,None]; return x
marks.append(('current',1.0)); out+=[clip(y),np.zeros((int(1.5*sr),2))]
for t in range(1,9):
    n,_=sf.read(f'{NEW}/B7-FREE2-t{t:02d}.wav'); n=mono(n); w=z.copy(); L=min(len(n),len(w)-k); w[k:k+L]+=g*n[:L,None]
    marks.append((t,round(sum(len(q) for q in out)/sr,1))); out+=[clip(w),np.zeros((int(1.5*sr),2))]
sf.write(f'{O}/reel-b7.wav',np.concatenate(out),sr,subtype='PCM_16'); print(marks)
json.dump({'note':__doc__,'b7_at_s':k/sr,'gain':g,'residual_db':red,'reel':marks},open(f'{O}/manifest.json','w'),indent=1)
