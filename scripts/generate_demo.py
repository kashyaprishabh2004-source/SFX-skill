import math, random, wave, struct
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'assets/sfx_library'; root.mkdir(exist_ok=True)
r=random.Random(42); rate=48000
for name,d in [('whoosh',0.8),('impact',0.5),('pop',0.15),('riser',1.2)]:
    samples=[]; smooth=0
    for i in range(int(rate*d)):
        t=i/rate; x=t/d; smooth=.92*smooth+.08*r.uniform(-1,1)
        if name=='whoosh': v=2*smooth*math.sin(math.pi*x)**2
        elif name=='impact': v=.7*math.sin(2*math.pi*(90*t-45*t*t))*math.exp(-12*t)+smooth*math.exp(-25*t)
        elif name=='pop': v=.6*math.sin(2*math.pi*(650*t-1200*t*t))*math.exp(-35*t)
        else: v=.35*math.sin(2*math.pi*(100*t+350*t*t))*math.sin(math.pi*x)**2
        samples.append(struct.pack('<h',int(max(-1,min(1,v))*28000)))
    with wave.open(str(root/(name+'.wav')),'wb') as w: w.setparams((1,2,rate,0,'NONE','not compressed')); w.writeframes(b''.join(samples))
