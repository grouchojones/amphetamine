"""Nietzsche (director 2026-12-20, after the whole play): the Man says it two ways; "2 and 3 are wrong. it says neet-shee" -- the
graffiti line in 2l (row 13, X-t04 62.76-68.02). New takes (s2l-m-graffiti, same direction, name spelled 'Neecha') put in place of the
old turn, level matched to it (the 'match' rule), the scene rendered, the line heard with two lines either side. Audition only."""
import json, subprocess, glob, sys, numpy as np, soundfile as sf
sr=44100; O='takes/2026-12-20-nietzsche-graffiti-audition'; R='takes/2026-12-20-s2l-m-graffiti'; ROW=13
d=json.load(open('direction/scene2l-cues.json',encoding='utf-8')); old=d['cues'][ROW]
assert old[2][0][:3]==["M",62.76,68.02]; out=[np.zeros((sr,2))]; marks=[]
for t in range(1,9):
    f=f'{R}/S2L-GRAF-t{t:02d}.wav'; ln=round(sf.info(f).duration,3); c=json.loads(json.dumps(d))
    c['cues'][ROW]=["X",old[1],[["M",0.0,ln,{"file":f,"match":[62.76,68.02]}]],old[3]]
    p=f'{O}/build/2l-cues-{t}.json'; json.dump(c,open(p,'w',encoding='utf-8'),indent=1,ensure_ascii=False)
    lab=f'aud-2l-nietzsche-{t}'; subprocess.run([sys.executable,'pipeline/scene2a.py',p,'--label',lab],capture_output=True,text=True)
    d0=sorted(glob.glob(f'takes/*-{lab}'))[-1]; L=json.load(open(f'{d0}/manifest.json',encoding='utf-8'))['lines']
    i=[k for k,x in enumerate(L) if x['file']==f][0]
    a=L[max(0,i-2)]['at_s']-0.3; b=L[min(len(L)-1,i+2)]['at_s']; y,_=sf.read(f'{d0}/scene.wav'); seg=y[int(a*sr):int(b*sr)].copy()
    q=int(.05*sr); seg[:q]*=np.linspace(0,1,q)[:,None]; seg[-q:]*=np.linspace(1,0,q)[:,None]
    marks.append(round(sum(len(z) for z in out)/sr,1)); out+=[seg,np.zeros((int(1.5*sr),2))]
sf.write(f'{O}/reel-2l.wav',np.concatenate(out),sr,subtype='PCM_16'); print(marks)
json.dump({'note':__doc__,'reel':marks},open(f'{O}/manifest.json','w'),indent=1)
