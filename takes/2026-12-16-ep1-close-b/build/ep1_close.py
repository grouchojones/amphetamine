"""Episode 1 (podcast E2): his "It's like a beating heart, the city at night." with a decay, not an uplift (listener, via the director; audition takes/2026-12-16-ep1-city-audition; director: "choose from 4 and 5" -> S2-07W-t06; the gap after it absorbs the length change), and her closing line "Do you feel it too?" replaced (director 2026-12-16: "let's audition some new closing lines";
pick: teasing take 1, takes/2026-12-16-ep1-close-teasing/W2Z-TEA-t01.wav, from takes/2026-12-16-ep1-close-audition/4-teasing.wav).
Edited into the locked dry master, never re-rendered: scene 2a re-rendered with the new line (takes/2026-12-16-ep1-s2a-mix-l; the
old cues re-render v5-s2a-mix-j bit for bit), the difference new - old (zero outside 43.75-45.75 s of the scene) added where scene 2a
sits in the master, at the gain it has there (both fitted: residual -101 dB = 16-bit rounding).
    python takes/2026-12-16-ep1-close-b/build/ep1_close.py
"""
import json, hashlib, subprocess, numpy as np, soundfile as sf, pyloudnorm as pl
from scipy.signal import fftconvolve, resample_poly
O="takes/2026-12-16-ep1-close-b"; SR=44100; sha=lambda p:hashlib.sha256(open(p,"rb").read()).hexdigest()
SRC="takes/2026-12-16-ep1-dry/amphetamine-ep1-master.wav"; assert sha(SRC)==json.load(open("casting/ep1-locked.json"))["master_sha256"]
OLD="takes/2026-12-08-v5-s2a-mix-j/scene.wav"; NEW="takes/2026-12-16-ep1-s2a-mix-l/scene.wav"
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
C=int((off+int(22.21*SR))/SR); sf.write(f"{O}/listen-city.wav",np.concatenate([np.zeros((SR,2)),z[(C-6)*SR:(C+10)*SR]]),SR,subtype="PCM_16")
q=np.round(z*32767)!=np.round(y*32767); ch=np.flatnonzero(q.any(1))
m=pl.Meter(SR)
R={"run":"2026-12-16-ep1-close-b","source":SRC,"source_sha256":sha(SRC),"old_scene":OLD,"new_scene":NEW,"new_lines":["takes/2026-12-16-ep1-city-whisper/S2-07W-t06.wav","takes/2026-12-16-ep1-close-teasing/W2Z-TEA-t01.wav"],
 "scene_2a_at_s":t(off),"gain":round(g,5),"fit_residual_db":round(float(res),1),"changed_span_s":[t(ch[0]),t(ch[-1]+1)],
 "length_s":t(len(z)),"lufs":round(m.integrated_loudness(z),2),"true_peak_dbtp":round(float(20*np.log10(np.abs(resample_poly(z,4,1,axis=0)).max())),2),
 "output_sha256":sha(W),"mp3_sha256":sha(MP),"tool":f"{O}/build/ep1_close.py","tool_sha256":sha(__file__)}
json.dump(R,open(f"{O}/manifest.json","w"),indent=2); print(json.dumps(R,indent=1))
