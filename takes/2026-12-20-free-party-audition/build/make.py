"""'A room, above an illegal free party. 1998. Enter a girl from stage left.' (director 2026-12-20, replacing 'A room, in London.').
Audition in place in the E2 master (close-e): the bed sums the voice unprocessed, so the old B7 take (B7-t04, trim 0.05-5.78) is found
by cross-correlation, its gain fitted by least squares and subtracted; each new take (room-free-party t01-t08) is laid at the same start,
loudness-matched to the old take (speech RMS). Audition only: the real change goes through the opening's builder."""
import json, numpy as np, soundfile as sf
from scipy.signal import fftconvolve
O='takes/2026-12-20-free-party-audition'; M='takes/2026-12-18-ep1-close-e/amphetamine-ep1-master.wav'
y,sr=sf.read(M); old,s2=sf.read('takes/2026-11-30-casting-ref-a-b7/B7-t04.wav'); assert s2==sr
mono=lambda x: x.mean(1) if x.ndim>1 else x
o=mono(old)[int(.05*sr):int(5.78*sr)]; ym=mono(y)
win=ym[int(80*sr):int(150*sr)]; c=fftconvolve(win,o[::-1],'valid'); k=int(np.argmax(np.abs(c)))+int(80*sr)
seg=y[k:k+len(o)]; Y=seg if seg.ndim>1 else seg[:,None]
g=float((Y.mean(1)@o)/(o@o)); res=Y-g*o[:,None]
red=10*np.log10((res**2).sum()/(Y**2).sum()); print('B7 at',round(k/sr,3),'s  gain',round(g,4),' residual',round(red,1),'dB')
z=y.copy(); z[k:k+len(o)]-=g*o[:,None]
rms=lambda x: np.sqrt((x[np.abs(x)>.02*np.abs(x).max()]**2).mean())
out=[np.zeros((sr,2))]; marks=[]
A,B=k-int(7*sr),k+int(14*sr)
def clip(x):
    x=x[A:B].copy(); q=int(.05*sr); x[:q]*=np.linspace(0,1,q)[:,None]; x[-q:]*=np.linspace(1,0,q)[:,None]; return x
marks.append(('old',1.0)); out+=[clip(y),np.zeros((int(1.5*sr),2))]
for t in range(1,9):
    n,_=sf.read(f'takes/2026-12-20-room-free-party/B7-FREE-t{t:02d}.wav'); n=mono(n)
    s=json.load(open('takes/2026-12-20-room-free-party/asr.json'))['results'][f'B7-FREE-t{t:02d}.wav']['segments']
    n=n[max(0,int((s[0]['start']-.03)*sr)):]; gn=g*rms(o)/rms(n); w=z.copy(); w[k:k+len(n)]+=gn*n[:,None]
    marks.append((t,round(sum(len(q) for q in out)/sr,1))); out+=[clip(w),np.zeros((int(1.5*sr),2))]
sf.write(f'{O}/reel-b7.wav',np.concatenate(out),sr,subtype='PCM_16'); print(marks)
json.dump({'note':__doc__,'b7_at_s':k/sr,'gain':g,'residual_db':red,'reel':marks},open(f'{O}/manifest.json','w'),indent=1)
