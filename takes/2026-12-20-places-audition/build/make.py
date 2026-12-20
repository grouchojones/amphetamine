"""The places acknowledgement (director 2026-12-20): "The places are real. The room is in the eaves of St Matthew's church, on Brixton
green, above the club called Mass. The markets, the vaults and the fire are Smithfield, where Fabric is now. The author left neurones in
both." Each take (ack-places t01-t08) inserted after the Matrix paragraph (M7), before Blake, by pipeline/acks.py --insert, with acks-f's
args (acks-f reproduced bit-exact by the changed tool). Clip: 4 s before the paragraph (the end of 'Make of that what you will') to 6 s
into Blake. Audition only."""
import json, numpy as np, soundfile as sf
sr=44100; O='takes/2026-12-20-places-audition'; out=[np.zeros((sr,2))]; marks=[]
for t in range(1,9):
    d=f'takes/2026-12-20-aud-acks-places-{t}'; m=json.load(open(f'{d}/manifest.json')); P=m['placed']; ins,blake=P[7],P[8]
    y,_=sf.read(f'{d}/acks.wav'); seg=y[int((ins['at_s']-4)*sr):int((blake['at_s']+6)*sr)].copy()
    q=int(.05*sr); seg[:q]*=np.linspace(0,1,q)[:,None]; seg[-q:]*=np.linspace(1,0,q)[:,None]
    marks.append(round(sum(len(z) for z in out)/sr,1)); out+=[seg,np.zeros((int(1.5*sr),2))]
sf.write(f'{O}/reel-places.wav',np.concatenate(out),sr,subtype='PCM_16'); print(marks)
json.dump({'note':__doc__,'reel':marks},open(f'{O}/manifest.json','w'),indent=1)
