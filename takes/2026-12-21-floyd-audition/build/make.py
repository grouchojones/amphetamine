"""The Pink Floyd acknowledgement (director's notes 2026-12-21, note 9; wording B, director: '"is from... by Pink Floyd."'):
"The local meatpacking glitterati. / is from The Fletcher Memorial Home by Pink Floyd." The Man, on the places paragraph's recipe
(ack-floyd t01-08). Each inserted after the places paragraph (acks-g's args + a second M7 insert), the acknowledgements built, and heard
from the places paragraph to the start of Blake. Audition only."""
import json, subprocess, glob, sys, numpy as np, soundfile as sf
sr=44100; O='takes/2026-12-21-floyd-audition'
G=json.load(open('takes/2026-12-20-acks-g/manifest.json'))['args']
base=['--man',G['man'],'--ghost',G['ghost'],'--voice-db',str(G['voice_db']),'--ghost-db',str(G['ghost_db']),'--para-gap',str(G['para_gap']),'--speaker-gap',str(G['speaker_gap']),
      '--lead',str(G['lead']),'--tail',str(G['tail']),'--wind-db',str(G['wind_db']),'--wind-under-db',str(G['wind_under_db']),'--wind-offset',str(G['wind_offset']),
      '--drop',G['drop'],'--end-after',*G['end_after']]
out=[np.zeros((sr,2))]; marks=[]
for t in range(1,9):
    f=f'takes/2026-12-21-ack-floyd/ACK-FLOYD-t{t:02d}.wav'; lab=f'aud-acks-floyd-{t}'
    r=subprocess.run([sys.executable,'pipeline/acks.py',*base,'--label',lab,'--insert',G['insert'][0],f'M7:{f}'],capture_output=True,text=True); assert r.returncode==0,r.stderr[-800:]
    d0=sorted(glob.glob(f'takes/*-{lab}'))[-1]; P=[(p['at_s'],p['at_s']+p['len_s']) for p in json.load(open(f'{d0}/manifest.json'))['placed']]
    if t==1: print(len(P),P)
    a=P[7][0]-0.5; b=P[9][0]+3.0   # places .. into Blake
    y,_=sf.read(f'{d0}/acks.wav'); seg=y[int(a*sr):int(b*sr)].copy(); q=int(.05*sr); seg[:q]*=np.linspace(0,1,q)[:,None]; seg[-q:]*=np.linspace(1,0,q)[:,None]
    marks.append(round(sum(len(z) for z in out)/sr,1)); out+=[seg,np.zeros((int(1.5*sr),2))]
sf.write(f'{O}/reel-acks.wav',np.concatenate(out),sr,subtype='PCM_16'); print('marks',marks)
json.dump({'note':__doc__,'reel':marks},open(f'{O}/manifest.json','w'),indent=1)
