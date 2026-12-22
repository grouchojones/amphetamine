"""'It's nearly light.' becomes 'It's nearly day.' (director's notes 2026-12-21, note 6: 'Match the original take's pitch, tone and level').
Recorded on the original take's exact recipe (S2N-NEW-B t02, v5-ghost-raid-b) with only the word changed: s2n-g-nearly-day t01-08.
Each put in place of the old take in 2n (same match span, same -6.1 dB trim, so the same level rule), the span 0 to 'day' + 0.11 s
(the original: 'light' ends 1.04, span 1.15). The scene rendered, the line heard with two lines either side. Audition only."""
import json, subprocess, glob, sys, numpy as np, soundfile as sf
sr=44100; O='takes/2026-12-21-nearly-day-audition'; R='takes/2026-12-21-s2n-g-nearly-day'
d=json.load(open('direction/scene2n-cues-v5.json',encoding='utf-8'))
ROW=[i for i,c in enumerate(d['cues']) if c[0]=='X' and 'ghost-raid-b/S2N-NEW-B-t02' in json.dumps(c)]; assert len(ROW)==1; ROW=ROW[0]; old=d['cues'][ROW]
A=json.load(open(f'{R}/asr.json'))['results']
out=[np.zeros((sr,2))]; marks=[]; spans={}
for t in range(1,9):
    fn=f'S2N-DAY-t{t:02d}.wav'; f=f'{R}/{fn}'; e=[w for w in A[fn]['segments'] if 'day' in w['text'].lower()][0]['end']
    c=json.loads(json.dumps(d)); new=json.loads(json.dumps(old)); new[2][0][2]=round(e+0.11,3); new[2][0][3]['file']=f; spans[t]=new[2][0][2]
    c['cues'][ROW]=new; p=f'{O}/build/2n-cues-{t}.json'; json.dump(c,open(p,'w',encoding='utf-8'),indent=1,ensure_ascii=False)
    lab=f'aud-2n-day-{t}'; r=subprocess.run([sys.executable,'pipeline/scene2a.py',p,'--label',lab],capture_output=True,text=True); assert r.returncode==0,r.stderr[-500:]
    d0=sorted(glob.glob(f'takes/*-{lab}'))[-1]; L=json.load(open(f'{d0}/manifest.json',encoding='utf-8'))['lines']
    i=[k for k,x in enumerate(L) if x['file']==f][0]
    a=L[max(0,i-2)]['at_s']-0.3; b=L[min(len(L)-1,i+2)]['at_s']; y,_=sf.read(f'{d0}/scene.wav'); seg=y[int(a*sr):int(b*sr)].copy()
    q=int(.05*sr); seg[:q]*=np.linspace(0,1,q)[:,None]; seg[-q:]*=np.linspace(1,0,q)[:,None]
    marks.append(round(sum(len(z) for z in out)/sr,1)); out+=[seg,np.zeros((int(1.5*sr),2))]
sf.write(f'{O}/reel-2n.wav',np.concatenate(out),sr,subtype='PCM_16'); print('row',ROW,'marks',marks,'spans',spans)
json.dump({'note':__doc__,'row':ROW,'spans':spans,'reel':marks},open(f'{O}/manifest.json','w'),indent=1)
