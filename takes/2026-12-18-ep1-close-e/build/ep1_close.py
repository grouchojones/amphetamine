"""E2 (project Ep1), 2026-12-18: the soliloquy's last line 'It's like a beating heart, the city at night.' replaced with the murmured
S2-SOL-M-t02 (director: 'too dramatic... defeated, almost murmured'; pick '1' of takes/2026-12-18-ep1-city-murmur-audition). Edited into
close-d (close-c + the closing-line splice), never re-rendered: scene 2a re-rendered (takes/2026-12-18-ep1-s2a-mix-o), the difference
new - old (mix-n; zero outside the line) added where scene 2a sits in the master, at the gain it has there.
    python takes/2026-12-18-ep1-close-e/build/ep1_close.py
"""
import json, hashlib, subprocess, numpy as np, soundfile as sf, pyloudnorm as pl
from scipy.signal import fftconvolve, resample_poly
O="takes/2026-12-18-ep1-close-e"; SR=44100; sha=lambda p:hashlib.sha256(open(p,"rb").read()).hexdigest()
SRC="takes/2026-12-18-ep1-close-d/amphetamine-ep1-master.wav"; assert sha(SRC)==json.load(open("takes/2026-12-18-ep1-close-d/manifest.json"))["output_sha256"]
OLD="takes/2026-12-18-ep1-s2a-mix-n/scene.wav"; NEW="takes/2026-12-18-ep1-s2a-mix-o/scene.wav"
y,_=sf.read(SRC); a,_=sf.read(OLD); b,_=sf.read(NEW); b=np.vstack([b,np.zeros((max(0,len(a)-len(b)),2))])[:len(a)]
# where scene 2a sits: correlate the unchanged 30-43.5 s against the master near 227.83 (its place in v5-stitch-g6) - 30.4
i0,i1=int(30*SR),int(43.5*SR); w0=int((227.83-30.4+30-3)*SR); win=y[w0:w0+int(19.5*SR)].mean(1)
k=int(np.argmax(fftconvolve(win,a[i0:i1].mean(1)[::-1],"valid"))); off=w0+k-i0
A=a[i0:i1]; Y=y[off+i0:off+i1]; g=float((A*Y).sum()/(A*A).sum()); res=10*np.log10(((Y-g*A)**2).mean())
d=(b-a)*g; nz=np.flatnonzero(np.abs(d).max(1)>1e-6); s0,s1=nz[0],nz[-1]+1
z=y.copy(); z[off+s0:off+s1]+=d[s0:s1]
W=f"{O}/amphetamine-ep1-master.wav"; MP=f"{O}/amphetamine-ep1.mp3"; sf.write(W,z,SR,subtype="PCM_16")
subprocess.run(["ffmpeg","-y","-loglevel","error","-i",W,"-b:a","192k",MP],check=True)
t=lambda i:round(i/SR,3); L=int((off+s0)/SR)
sf.write(f"{O}/listen-close.wav",np.concatenate([np.zeros((SR,2)),z[(L-8)*SR:(L+12)*SR]]),SR,subtype="PCM_16")
C=int(off/SR); sf.write(f"{O}/listen-soliloquy.wav",np.concatenate([np.zeros((SR,2)),z[(C-2)*SR:(C+30)*SR]]),SR,subtype="PCM_16")
q=np.round(z*32767)!=np.round(y*32767); ch=np.flatnonzero(q.any(1))
m=pl.Meter(SR)
R={"run":"2026-12-18-ep1-close-e","source":SRC,"source_sha256":sha(SRC),"old_scene":OLD,"new_scene":NEW,"new_lines":["takes/2026-12-18-ep1-soliloquy-murmur/S2-SOL-M-t02.wav"],
 "scene_2a_at_s":t(off),"gain":round(g,5),"fit_residual_db":round(float(res),1),"changed_span_s":[t(ch[0]),t(ch[-1]+1)],
 "length_s":t(len(z)),"lufs":round(m.integrated_loudness(z),2),"true_peak_dbtp":round(float(20*np.log10(np.abs(resample_poly(z,4,1,axis=0)).max())),2),
 "output_sha256":sha(W),"mp3_sha256":sha(MP),"tool":f"{O}/build/ep1_close.py","tool_sha256":sha(__file__)}
json.dump(R,open(f"{O}/manifest.json","w"),indent=2); print(json.dumps(R,indent=1))
