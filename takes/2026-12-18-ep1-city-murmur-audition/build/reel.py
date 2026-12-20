"""Audition: E2's soliloquy ending, 'It's like a beating heart, the city at night.' murmured (director 2026-12-18: 'too dramatic, it
should be defeated, almost murmured'). Scene 2a rendered with each candidate in row 13 (timing kept: the next line starts where it did);
clips 17.0-26.0 s of the scene (from 'The sound of no rain falling'), 0 = current. 1 s lead, 2 s between in all.mp3. No level changes."""
import json, numpy as np, soundfile as sf, subprocess
O='takes/2026-12-18-ep1-city-murmur-audition'; sr=44100
C={'0':('takes/2026-12-18-ep1-s2a-mix-n','current: S2-SOL-C-t05'),'1':('takes/2026-12-18-ep1-s2a-city-1','S2-SOL-M-t02'),'2':('takes/2026-12-18-ep1-s2a-city-2','S2-SOL-M-t05'),
   '3':('takes/2026-12-18-ep1-s2a-city-3','S2-SOL-N-t04'),'4':('takes/2026-12-18-ep1-s2a-city-4','S2-SOL-N-t03'),'5':('takes/2026-12-18-ep1-s2a-city-5','S2-SOL-M-t04')}
base,_=sf.read('takes/2026-12-18-ep1-s2a-mix-n/scene.wav'); al=[np.zeros((sr,2))]; chk={}
for k,(r,n) in C.items():
    y,_=sf.read(f'{r}/scene.wav'); m=min(len(y),len(base)); dd=np.flatnonzero(np.abs(y[:m]-base[:m]).max(1)>1e-6)
    chk[k]={'take':n,'length_same':len(y)==len(base),'differs_s':[round(dd[0]/sr,2),round(dd[-1]/sr,2)] if len(dd) else None}
    c=y[17*sr:26*sr]; sf.write(f'{O}/{k}.wav',np.concatenate([np.zeros((sr,2)),c]),sr,subtype='PCM_16'); al+=[c,np.zeros((2*sr,2))]
sf.write(f'{O}/all.wav',np.concatenate(al),sr,subtype='PCM_16')
for k in list(C)+['all']: subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f'{O}/{k}.wav','-b:a','192k',f'{O}/{k}.mp3'])
json.dump({'run':O.split('/')[-1],'clips':chk,'takes_from':['takes/2026-12-18-ep1-soliloquy-murmur','takes/2026-12-18-ep1-soliloquy-murmur-b']},open(f'{O}/manifest.json','w'),indent=1); print(json.dumps(chk))
