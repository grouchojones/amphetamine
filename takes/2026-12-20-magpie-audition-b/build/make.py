"""'Oh, the magpie swoops.' (2m row 10), second round. Director: "all wrong. they all have a bright, surprised 'oh'. it should be
resigned 'ohhhh' or remove the oh altogether" ... "maybe ah not oh?". Takes 1-4 resigned Ohhh (s2m-w-magpie-resigned), 5-8 no 'oh'
(s2m-w-magpie-nooh), 9-12 resigned Ahh (s2m-w-magpie-ah). Each put in place of the old take, level matched to it with its -1 dB, the
scene rendered, the line heard with two lines either side. Audition only."""
import json, subprocess, glob, sys, numpy as np, soundfile as sf
sr=44100; O='takes/2026-12-20-magpie-audition-b'; ROW=10
F=[f'takes/2026-12-20-s2m-w-magpie-resigned/S2M-W-MAGR-t{t:02d}.wav' for t in range(1,5)]+\
  [f'takes/2026-12-20-s2m-w-magpie-nooh/S2M-W-MAGN-t{t:02d}.wav' for t in range(1,5)]+\
  [f'takes/2026-12-20-s2m-w-magpie-ah/S2M-W-MAGA-t{t:02d}.wav' for t in range(1,5)]
d=json.load(open('direction/scene2m-cues.json',encoding='utf-8')); old=d['cues'][ROW]; assert 'S2M-W3b' in old[2][0][3]['file']
out=[np.zeros((sr,2))]; marks=[]
for t,f in enumerate(F,1):
    c=json.loads(json.dumps(d)); new=json.loads(json.dumps(old)); new[2][0][2]=round(sf.info(f).duration,3); new[2][0][3]['file']=f
    c['cues'][ROW]=new; p=f'{O}/build/2m-cues-{t}.json'; json.dump(c,open(p,'w',encoding='utf-8'),indent=1,ensure_ascii=False)
    lab=f'aud-2m-magpie-b{t}'; subprocess.run([sys.executable,'pipeline/scene2a.py',p,'--label',lab],capture_output=True,text=True)
    d0=sorted(glob.glob(f'takes/*-{lab}'))[-1]; L=json.load(open(f'{d0}/manifest.json',encoding='utf-8'))['lines']
    i=[k for k,x in enumerate(L) if x['file']==f][0]
    a=L[max(0,i-2)]['at_s']-0.3; b=L[min(len(L)-1,i+2)]['at_s']; y,_=sf.read(f'{d0}/scene.wav'); seg=y[int(a*sr):int(b*sr)].copy()
    q=int(.05*sr); seg[:q]*=np.linspace(0,1,q)[:,None]; seg[-q:]*=np.linspace(1,0,q)[:,None]
    marks.append(round(sum(len(z) for z in out)/sr,1)); out+=[seg,np.zeros((int(1.5*sr),2))]
sf.write(f'{O}/reel-2m.wav',np.concatenate(out),sr,subtype='PCM_16'); print(marks)
json.dump({'note':__doc__,'takes':F,'reel':marks},open(f'{O}/manifest.json','w'),indent=1)
