"""Audition reel: 'Do you feel it too?' with the weight on you and too. Dry, -20 LUFS, 1 s lead, 1.5 s between clips."""
import json, numpy as np, soundfile as sf, pyloudnorm as pl, subprocess
O='takes/2026-12-18-ep1-feel-audition-b'; sr=44100; M=pl.Meter(sr)
C={'0':('takes/2026-12-17-ep1-feel-rp1/W2Z-RP1-t03.wav','last reel no. 2, for reference: the weight on feel (too 6 dB under it)'),
 '1':('takes/2026-12-18-ep1-feel-yt2/W2Z-YT2-t03.wav','take 2\'s direction with too leaned on: you +2.4 dB, too -0.9 against feel'),
 '2':('takes/2026-12-18-ep1-feel-yt2/W2Z-YT2-t05.wav','same direction: too the loudest word (+1.3), you level'),
 '3':('takes/2026-12-18-ep1-feel-yt1/W2Z-YT1-t04.wav','one warm direction, both starred: you +2.3, too level'),
 '4':('takes/2026-12-18-ep1-feel-yt3/W2Z-YT3-t02.wav','weight on you and too, feel thrown away: you +2.8, too lifts'),
 '5':('takes/2026-12-18-ep1-feel-yt3/W2Z-YT3-t04.wav','same: you +2.3, too +0.7 and falls')}
all_=[np.zeros(sr)]
for k,(f,n) in C.items():
    x,_=sf.read(f); x=x.mean(1) if x.ndim>1 else x
    x=pl.normalize.loudness(x,M.integrated_loudness(x),-20.0)
    y=np.concatenate([np.zeros(sr),x]); sf.write(f'{O}/{k}.wav',y,sr,subtype='PCM_16')
    all_+= [x,np.zeros(int(1.5*sr))]
sf.write(f'{O}/all.wav',np.concatenate(all_),sr,subtype='PCM_16')
for k in list(C)+['all']: subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f'{O}/{k}.wav','-b:a','192k',f'{O}/{k}.mp3'])
json.dump({'run':O.split('/')[-1],'what':"Director on reel 1: '2 is the best voice but the emphasis is on feel but i want it on you and too'. Three new directions, 6 takes each (yt1-yt3), all word-perfect; per-word level and pitch measured against 'feel'; the five with you and too at or above feel shown, take 2 as 0.",
 'cues':{'yt1':'[sarcastic, pointed, seductive, warm] Do *you* feel it *too*?','yt2':'[sarcastic, pointed] Do *you* [light, quick] feel it [softening, seductive, warm, leaning on the word] *too*?','yt3':'[sarcastic, pointed, warm and seductive, the weight on you and on too, feel it thrown away] Do *YOU* feel it *TOO*?'},
 'clips':{k:{'file':f,'note':n} for k,(f,n) in C.items()}},open(f'{O}/manifest.json','w'),indent=1)
