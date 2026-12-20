import numpy as np, soundfile as sf, json, sys
from scipy.signal import fftconvolve, resample_poly
X,sr=sf.read('takes/2026-12-20-v5-stitch-x30/continuous.wav'); X=X.mean(1) if X.ndim>1 else X
M='takes/2026-12-18-render-pass-masters-b'
EP={"E2":(f"{M}/E2-master.wav",251.1),"E3":(f"{M}/E3-master.wav",None),"E4":(f"{M}/E4-master.wav",None),"E5":(f"{M}/E5-master.wav",507.54)}
ms=json.load(open(f'{M}/masters.json',encoding='utf-8'))['episodes']
xd=resample_poly(X,1,10)
out={}
for ep,(f,th) in EP.items():
    y,_=sf.read(f); y=y.mean(1) if y.ndim>1 else y
    cr=ms[ep].get('credits_gain_from_s'); end=(cr[0] if cr else th or len(y)/sr)-1.0
    # align on a 20 s chunk from the middle of the body
    c0=int(min(60,end/2)*sr); ch=y[c0:c0+20*sr]; chd=resample_poly(ch,1,10)
    cc=fftconvolve(xd,chd[::-1],'valid'); k=int(np.argmax(cc))*10
    best=None
    for d in range(-20,21):
        s=k+d; a=X[s:s+len(ch)]; g=(a@ch)/(a@a); r=np.sum((ch-g*a)**2)
        if best is None or r<best[0]: best=(r,s,g)
    off=best[1]-c0; g=best[2]   # x index = y index + off
    b0=int(1.0*sr); b1=int(end*sr); b0=max(b0,-off)
    yy=y[b0:b1]; xx=X[b0+off:b1+off]; g=(xx@yy)/(xx@xx)
    W=sr; n=len(yy)//W; bad=[]
    for i in range(n):
        a=yy[i*W:(i+1)*W]; e=a-g*xx[i*W:(i+1)*W]; p=np.mean(a**2)+1e-12
        rr=10*np.log10(np.mean(e**2)/p+1e-15)
        if rr>-40: bad.append((round((b0+i*W)/sr,1),round(rr,1)))
    runs=[]
    for t,r in bad:
        if runs and t-runs[-1][1]<=1.01: runs[-1][1]=t; runs[-1][2]=max(runs[-1][2],r)
        else: runs.append([t,t,r])
    tot=10*np.log10(np.sum((yy-g*xx)**2)/np.sum(yy**2))
    out[ep]=dict(play_offset_s=round(off/sr,3),body_s=[round(b0/sr,1),round(b1/sr,1)],gain_db=round(20*np.log10(g),2),residual_db=round(tot,1),differs=[[a,b+1,r] for a,b,r in runs])
    print(ep,out[ep],flush=True)
json.dump(out,open(sys.argv[1],'w'),indent=1)
