"""Post-hoc capacity check only. No hand formula is used as a predictor in learned methods."""
from cards import *
def go():
    x,y=arrays()
    a,h,b,ex,s,d,f,j,armor,hp=np.moveaxis(x,-1,0)
    z=np.stack([np.minimum(hp,np.maximum((a+s)*h+j*ex-armor,0)),b+d+f*ex],axis=-1)
    detail=[];cases=[]
    for ep in (0,1):
        groups=[*range(8),*range(24,32)]if not ep else list(range(8,24))
        for k in [*groups,*range(32,40)]:
            bad=y[k,...,ep]!=z[k,...,ep]
            detail.append(dict(group=k,ep=ep,miss=int(bad.sum()),paired=int((~bad).all(-1).sum()),roots=len(bad)))
            if bad.any():
                i,t=map(int,np.argwhere(bad)[0]);cases.append((k,ep,i,t,x[k,i,t].tolist(),int(y[k,i,t,ep]),int(z[k,i,t,ep])))
        dct=defaultdict(Counter)
        for i in groups:
            for s0 in range(256):
                for side in [0,1]:
                    v=x[i,s0,side].tolist()
                    dct[tuple(v if not ep else v[:8])][int(y[i,s0,side,ep])]+=1
        print(ep,'contradiction',sum(sum(v.values())-max(v.values())for v in dct.values()),'misses',[(d0['group'],d0['miss'])for d0 in detail if d0['ep']==ep and d0['miss']])
    table('card-capacity',detail);put('card-limits.json',cases)
    print(cases[:4])
if __name__=='__main__':
    with job('card-capacity'):go()
