"""One precommitted prefix per arm. No file inputs for the forecast executable."""
from intake import *
import numpy as np
from contextlib import contextmanager
from collections import defaultdict
KS=[0,1,2,3,4,8,16,32]
VIEW='view2'
def thin(b):
    assert not b['end']
    return {k:b[k]for k in ['pub','menu','first','base','via']}
def evidence(b):
    return {**thin(b),'deep':b['deep'],'bills':b['bills'],'chosen':b['chosen']}
def packet(a,S,T):
    b=lambda i:a['rows'][i][-1]
    assert len(S)==len({hand(b(i))for i in S}) and not {hand(b(i))for i in S}&{hand(b(i))for i in T}
    return [[evidence(b(i)) for i in S],[thin(b(i))for i in T]]
def order(a,key,j,mask=0,sparse=False):
    seed=int(sha(raw(['fixedCX23',key,j,mask,sparse]))[:16],16)
    if not sparse:return masks(a,seed)
    shown=focus(a,mask)
    groups=defaultdict(list)
    for i in shown:
        b=a['rows'][i][-1]
        if hand(b):groups[hand(b)].append(i)
    gen=random.Random(seed)
    ls=list(groups.values());gen.shuffle(ls)
    return shown,[gen.choice(g)for g in ls]
def route(a,T,pool,k,sparse):
    s=pool[:k]
    if not sparse:return s,T
    ids={hand(a['rows'][j][-1])for j in s}
    return s,[j for j in T if hand(a['rows'][j][-1]) and hand(a['rows'][j][-1])not in ids]
@contextmanager
def encoder():
    d=OUT/'bin'/VIEW
    assert digest(d/'tree9.exe')==read(d/'pin.json')['exe']
    with subprocess.Popen([d/'tree9.exe'],stdin=-1,stdout=-1)as p:
        def send(items):
            p.stdin.write(orjson.dumps(items)+b'\n');p.stdin.flush()
            line=p.stdout.readline()
            assert line
            return np.array(orjson.loads(line),np.float32).reshape(-1,68)
        try:yield send
        finally:p.stdin.close();assert p.wait()==0
def examples(rank,x):
    key=x['key']
    for j,a in enumerate(x['data']['arms']):
        b=lambda i:a['rows'][i][-1]
        for mask in range(12):
            T,p=order(a,key,j,mask)
            if not p:continue
            k=[1,2,3,3,4,8,1,2,3,4,8,16][(mask+rank+j)%12]
            s,t=route(a,T,p,k,False)
            packet0=packet(a,s,t)
            mean_d=mean(b(i)['deep']-b(i)['base']for i in s)
            mean_b=mean(b(i)['base']for i in s)
            norm=sum(a['rows'][i][2]for i in t)
            yy=[]
            for i in t:
                z=b(i);q=z['first'];delta=z['deep']-z['base'];fit=mean_d+.5*(mean_b-z['base'])
                for u,m in enumerate(z['menu']):
                    y=z['bills'][u]-z['bills'][q]-(m[2]-z['base'])
                    yy.append([delta,fit,y,a['rows'][i][2]/norm,int(q==u),len(z['menu']),rank])
            yield packet0,yy
def trainset():
    stats=Counter();X=[];Y=[];labels=set();strong=Counter()
    pairs=[r for r in get('counts/e.gz')['rows'] if r['k']>=1]
    with encoder()as enc:
        for rank,q in enumerate(pairs):
            x=source('e',q['key']);g=list(examples(rank,x))
            if not g:continue
            u=enc([s for s,y in g])
            y=np.array([z for s,w in g for z in w],np.float32)
            assert len(y)==len(u) and np.isfinite(u).all()
            if rank<12:
                same=enc([[s[::-1],t]for (s,t),_ in g])
                assert np.max(abs(u-same))<1e-5
                first=x['data']['arms'][0]
                from copy import deepcopy
                z=deepcopy(first)
                T,p=order(z,q['key'],0)
                for i in T:z['rows'][i][-1].update(deep=-999,bills=[],chosen=999,times=[999],work=[999])
                assert packet(z,p[:3],T)==packet(first,p[:3],T)
                try:packet(first,T[:1],T)
                except AssertionError:stats['collision']+=1
                else:raise RuntimeError('hand leak')
            stats['masks']+=len(g);stats['orders']+=int(rank<12)
            X.append(u);Y.append(y);labels.add(q['donor'])
            # Only count strictly compatible training labels. No archived simulation is
            # used as a new acceptance score or as a per-hand training label.
            suffix='run01/cont/ecompare/full/'+q['key']+'-00000.gz'
            if suffix in manifest():
                item=historical(suffix[6:])['record']
                strong['records']+=1
                paths=[item['menu'][j]for j in item['ids']]
                hit=sum(a['path']in paths for a in x['data']['arms'])
                strong['both' if hit==2 else 'one' if hit else 'none']+=1
    X=np.concatenate(X);Y=np.concatenate(Y)
    v=dict(worlds=len(labels),roots=len(pairs),shape=X.shape,targets=int(sum(Y[:,4])),tests=dict(stats),strong=dict(strong))
    info(v)
    import io
    b=io.BytesIO();np.savez_compressed(b,x=X,y=Y)
    save('data/train.npz',b.getvalue());save('data/train.json',dict(v,hash=digest(OUT/'data/train.npz')))
if __name__=='__main__':trainset()
