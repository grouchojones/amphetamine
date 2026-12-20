"""Woman's discordant moments (director 2026-12-20, after the whole play): "He's off on one." (2k, 'too bitter') and "Oh, the magpie
swoops." (2m), "both the same problem. too close, too breathy. not like the words around them... both over-acted."
Each new take (s2k-w-offonone, s2m-w-magpie: plain, normal distance, not breathy) put in place of the old turn, level matched to it
(the 'match' rule; magpie keeps its -1 dB), the scene rendered, and the line heard with the lines around it. Audition only."""
import json, subprocess, numpy as np, soundfile as sf, sys
sr=44100; O='takes/2026-12-20-woman-discord-audition'
JOBS=[("2k","direction/scene2k-cues.json",7,"takes/2026-12-20-s2k-w-offonone","S2K-W-OFF",lambda f,ln:["X","takes/2026-12-04-s2k-xb/X-t06.wav",[["W",0.0,ln,{"file":f,"match":[19.32,21.06]}]],0.45]),
      ("2m","direction/scene2m-cues.json",10,"takes/2026-12-20-s2m-w-magpie","S2M-W-MAG",lambda f,ln:None)]
reel={}
for sc,cf,row,R,U,mk in JOBS:
    d=json.load(open(cf,encoding='utf-8')); old=d['cues'][row]; out=[np.zeros((sr,2))]; marks=[]
    for t in range(1,9):
        f=f'{R}/{U}-t{t:02d}.wav'; ln=round(sf.info(f).duration,3); c=json.loads(json.dumps(d))
        if sc=="2k": assert old[2][0][:3]==["W",19.32,21.06]; new=mk(f,ln); new[3]=old[3]
        else: new=json.loads(json.dumps(old)); assert 'S2M-W3b' in new[2][0][3]['file']; new[2][0][2]=ln; new[2][0][3]['file']=f
        c['cues'][row]=new; p=f'{O}/build/{sc}-cues-{t}.json'; json.dump(c,open(p,'w',encoding='utf-8'),indent=1,ensure_ascii=False)
        lab=f'aud-{sc}-woman-{t}'; r=subprocess.run([sys.executable,'pipeline/scene2a.py',p,'--label',lab],capture_output=True,text=True)
        run=[l for l in r.stdout.split() if False]; import glob; d0=sorted(glob.glob(f'takes/*-{lab}'))[-1]
        m=json.load(open(f'{d0}/manifest.json',encoding='utf-8')); L=m['lines']; i=[k for k,x in enumerate(L) if x['file']==f][0]
        a=L[max(0,i-2)]['at_s']-0.3; b=L[min(len(L)-1,i+2)]['at_s']; y,_=sf.read(f'{d0}/scene.wav'); seg=y[int(a*sr):int(b*sr)].copy()
        q=int(.05*sr); seg[:q]*=np.linspace(0,1,q)[:,None]; seg[-q:]*=np.linspace(1,0,q)[:,None]
        marks.append(round(sum(len(z) for z in out)/sr,1)); out+=[seg,np.zeros((int(1.5*sr),2))]
    sf.write(f'{O}/reel-{sc}.wav',np.concatenate(out),sr,subtype='PCM_16'); reel[sc]=marks; print(sc,marks,flush=True)
json.dump({'note':__doc__,'reels':reel},open(f'{O}/manifest.json','w'),indent=1)
