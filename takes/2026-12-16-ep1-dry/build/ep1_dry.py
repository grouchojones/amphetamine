"""Episode 1 (podcast E2), dry opening (2026-12-16). Director: "i made a mistake with this episode. i want to cut the early theme
music at 1.20. the dry audio of ep2 is superior. end credits are perfect."
From the locked retrofit (takes/2026-12-16-ep1-retrofit), edited: the theme's statement taken out whole by cutting the span between
the quiet before it (1 s of wind, 76.3-77.4 s) and the air after it (106.4-107.9 s), joined with a 0.4 s quarter-sine crossfade in
wind only. Everything else is the retrofit's audio, moved earlier by the cut. Nothing recorded; gain and fades only.
    python takes/2026-12-16-ep1-dry/build/ep1_dry.py
"""
import json, hashlib, subprocess, numpy as np, soundfile as sf, pyloudnorm as pl
from scipy.signal import resample_poly
O="takes/2026-12-16-ep1-dry"; SR=44100; n=lambda t:int(round(t*SR)); sha=lambda p:hashlib.sha256(open(p,"rb").read()).hexdigest()
SRC="takes/2026-12-16-ep1-retrofit/amphetamine-ep1-master.wav"; assert sha(SRC)==json.load(open("casting/ep1-locked.json"))["master_sha256"]
y,_=sf.read(SRC); A,B,XF=77.2,106.6,0.4
qs=lambda m:np.sin(np.linspace(0,np.pi/2,m))
a=y[:n(A)]; b=y[n(B)-n(XF):]; x=n(XF)
mid=a[-x:]*qs(x)[::-1][:,None]+b[:x]*qs(x)[:,None]
z=np.concatenate([a[:-x],mid,b[x:]]); cut=(len(y)-len(z))/SR
W=f"{O}/amphetamine-ep1-master.wav"; MP=f"{O}/amphetamine-ep1.mp3"; sf.write(W,z,SR,subtype="PCM_16")
subprocess.run(["ffmpeg","-y","-loglevel","error","-i",W,"-b:a","192k",MP],check=True)
sf.write(f"{O}/listen-join.wav",np.concatenate([np.zeros((SR,2)),z[n(62):n(100)]]),SR,subtype="PCM_16")
m=pl.Meter(SR)
R={"run":"2026-12-16-ep1-dry","source":SRC,"source_sha256":sha(SRC),"cut_s":[A-XF,B],"crossfade_s":XF,"removed_s":round(cut,3),
 "after_cut":"every time from the join on is earlier by removed_s","length_s":round(len(z)/SR,3),"lufs":round(m.integrated_loudness(z),2),
 "true_peak_dbtp":round(float(20*np.log10(np.abs(resample_poly(z,4,1,axis=0)).max())),2),"output_sha256":sha(W),"mp3_sha256":sha(MP),
 "tool":f"{O}/build/ep1_dry.py","tool_sha256":sha(__file__)}
json.dump(R,open(f"{O}/manifest.json","w"),indent=2); print(json.dumps(R,indent=1))
