"""Second implementation of masks, within-fight targets and the sampler (one frozen block)."""
from service1 import *
def license(r):
    if r['status']!='FULL':
        assert not r['mask'] and r['errors']
        return []
    size=r['C']
    if not r['explore']:return ['Y']*size
    def u(k):return int(key('explore',r['entry'],k)[:13],16)*2**-52
    J=1+int(u('start')>=.6)+int(u('start')>=.9)
    first=next((z['turn'] for z in r['actions']),None)
    stop=J+2 if first is None else first+int(u('span')>=.5)+int(u('span')>=.8)
    assert (J,first,stop)==(r['J'],r['trigger'],r['end'])
    if size+1<J:return ['Y']*size
    out=['-']*size
    if J==3:out[0]='B'
    for t in range(stop-1,size):out[t]='Y'
    return out
def recalc(rows,meta,w):
    loss=np.full(len(meta),np.nan)
    base=0
    for j,r in enumerate(rows):
        license1=license(r);assert license1==r['mask']
        ids=[]
        for t,c in enumerate(license1):
            i=base+t
            assert meta[i,0]==j and meta[i,1]==t and meta[i,6]=='-BY'.index(c) and meta[i,5]==r['hp']
            if c=='B':
                assert t+1<len(license1) and license1[t+1]=='-'
                loss[i]=meta[i,4]-w[i+1]
            if c=='Y':ids.append(i)
        if ids:
            assert ids==list(range(ids[0],base+len(license1)))
            y=float(r['hp'])
            for i in ids[::-1]:
                loss[i]=meta[i,4]-y
                y=.7*y+.3*w[i]
        base+=len(license1)
    assert base==len(meta)
    return loss
def redo(rows,seed,n):
    bins=defaultdict(list);pos=0
    for r in rows:
        good=[pos+i for i,c in enumerate(r['mask']) if c in ('Y','B')]
        pos+=len(r['mask'])
        if not good:continue
        h={'extra':'X','shared':'S','single_E':'E','single_G':'G','pair_E':'E','pair_G':'G'}[r['kind']]
        bins[r['room'],h,r['source']].append(good)
    result={k:np.zeros((n,160),dtype=np.int32) for k in 'NGE'}
    for rid,room in enumerate(TIERS):
        for role,arms in [('S','NGE'),('X','N'),('E','E'),('G','NG')]:
            names=['natural','persistent','open','plain'][:1 if role=='X' else 4]
            for src in names:
                parts=[room,role,src]
                subset=bins[tuple(parts)]
                if src!='natural' and not all(bins[room,h,src] for h in ('S' if role=='S' else 'GE')):
                    subset=[v for k in names[1:] for v in bins[room,role,k]]
                width=40 if role=='X' else 20
                g=np.random.Generator(np.random.PCG64(int(key('learn',seed,*parts)[:16],16)))
                indices=g.integers(len(subset),size=(n,width));fractions=g.random((n,width))
                for i in range(n):
                    for col in range(width):
                        if src!='natural':
                            z=(width*i+col)%7
                            if z not in dict(persistent=range(3 if role=='S' else 4),open=range(3 if role=='S' else 4,6),plain=[6])[src]:continue
                        slot=rid*80+(40 if role=='X' or src!='natural' else 0)+(20 if role in 'EG' else 0)+col
                        pool=subset[indices[i,col]]
                        ix=pool[int(len(pool)*fractions[i,col])]
                        for a in arms:
                            if a=='N' and src!='natural':continue
                            result[a][i,slot]=ix
    return result
def curve(name,step,pred,dev):
    masks=[dev.dev_tiers==dev.v.number('group',g) for g in TIERS]
    y=dev.all['y'][dev.dev].astype('f8')
    assert pred.shape==y.shape==(28024,)
    out=dict(name=name,step=step)
    for g,mask in zip(TIERS,masks):
        delta=pred[mask]-y[mask]
        out[g+'_rmse']=np.linalg.norm(delta)/np.sqrt(len(delta))
        out[g+'_bias']=delta.mean()
        out[g+'_count']=len(delta)
    out['rmse']=np.sqrt(np.mean([out[g+'_rmse']**2 for g in TIERS]))
    return out
