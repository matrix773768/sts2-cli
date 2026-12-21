"""Offline, deterministic reconstruction. No access to any L6 question or answer."""
from audit import *
from collections import Counter
from itertools import chain

def reference(q,w):
    g,r=q[:2];assert g in (5,6,7,8,18) and r in (1,2,3)
    vs=[]
    for face,code,k,cost,level,on,foreign,grammar,ex in w:
        hits=k if code==6 else code
        b=level if on and (grammar,foreign) in [(0,0),(1,1)] else 0
        vs.append({5:hits*face,6:b,7:hits*(face+q[3]),8:hits*face+b,18:b*hits}[g])
    return vs,(max,min,sum)[r-1](vs)
def check4(rows):
    assert len(rows)==4
    for j,(q,w,y) in enumerate(rows):
        assert q==rows[0][0] and reference(q,w)[1]==y
        if j%2:
            _,v,x=rows[j-1]
            assert (x!=y)==(j==1)
            def visibles(w):
                return [(c[1],c[7],c[8]) for c in w]
            assert visibles(w)==visibles(v) and len(w)==len(v) and w!=v
def build(read):
    d=defs(read);split=json.loads(read('split.json').read_bytes())
    seen=set();nsets=0; original=d['record']; d['record']=lambda q,w:(q,w,None)
    def register(w):return sig(sorted(w))
    for l,n in enumerate([16384,24576,32768,24576,16384,16384]):
        for off,(t,N) in enumerate([('train',n),('dev',8192),('retro',256)]):
            rng=random.Random(351008+10000*l+off);keys=[]
            for i in range(N):
                while True:
                    w=d['random_question'](rng,l,i)[1]
                    h=register(w)
                    if h not in seen:break
                seen.add(h);keys.append(h)
            assert sig(keys)==split[t+str(l)]['ancestor'];nsets+=1
    print('Validated ancestor digests',nsets,'worlds',len(seen))
    d['record']=original
    def make(seed):
        rows=[];ids=[];skips=[]
        for i in range(2048):
            rng=random.Random(seed+i)
            while True:
                z,_=d['primary'](i,rng);hh=[register(w) for q,w,y in z]
                if len(set(hh))==4 and not seen.intersection(hh):break
                skips.append(i)
            check4(z);rows.extend(z);ids.extend(hh);seen.update(hh)
        return rows,sig(ids),skips
    old,h,skip=make(29710007)
    assert h==split['primary']['ancestor'] and skip==json.loads(read('dedup.json').read_bytes())['ids']
    print('Restored original 2048 groups',h,'excluded draws',skip)
    new,h,skip=make(58032173)
    print('New 2048 groups',h,'excluded draws',len(skip))
    # Full factorial, paired reductions and irrelevant-threshold swap. Do not filter ties.
    rng=random.Random(58032174);grid=[]
    for i in range(512):
        while True:
            w=d['draw'](rng,4);key=register(w)
            if key not in seen:break
        seen.add(key)
        base=d['qbase'](rng,5,1,4)
        for g in (5,6,7,8,18):
            for r in (1,2,3):
                for t in (base[4],0):
                    q=base.copy();q[0]=g;q[1]=r;q[4]=t
                    y=d['exact'](q,w)
                    assert y==reference(q,w)[1]
                    grid.append([q,w,y])
    print('Paired grid rows',len(grid),'sha',sig(grid))
    for g in [5,6,7,8,18]:
        xs=[reference(q,w)[0] for q,w,y in grid if q[0]==g and q[1]==1 and q[4]>0]
        print('g',g,'informative min!=max',sum(max(x)!=min(x) for x in xs),'of',len(xs))
    return dict(old=old,new=new,grid=grid)
if __name__=='__main__':
    assert __debug__
    pp=build(verify(Path(sys.argv[1])))
    for k,v in pp.items():print(k,sig(v))
