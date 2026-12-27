"""Join at public visit and exact candidate path; use no split-2 outcomes."""
from bridge4 import *
import numpy as np
def rows():
    return [a for a in history('real/source.gz')['rows'] if a['split']!=2]
def stream(folder,k):
    with gzip.open(Z3/'full'/folder/f'{k}.gz') as f:
        for q in f:yield json.loads(q)
def pack():
    guard()
    r=rows()
    assert len(r)==13274
    menus=[];visits=[];rates=Counter()
    a=np.empty((407788,373),'f4')
    b=np.empty((407788,16),'i4')
    pos=0
    for k in range(8):
        mem=np.memmap(Z3/f'full/bank/{k}.f32',mode='r',dtype='<f4').reshape(-1,373)
        j=0
        for rec,x,y in zip(*(stream(op,k) for op in ['bank','G2','F3']),strict=True):
            i=rec['index']
            assert i==x['index']==y['index'] and rec['salt']==number('visit3','full',r[i]['entry'])
            visits.append([i,rec['salt'],[m[3] for m in rec['M']]])
            p=0
            for m in rec['M']:
                step,key,n,choice,_,_,_,_,_,auto,g1=m
                if auto:
                    tail=[]
                    start=pos
                    for t in range(p,p+n):
                        f,u,v=(z['F'][t] for z in (rec,x,y))
                        assert f==u[:7]==v[:7] and u[:2]==[step,t-p]
                        q=-1
                        if not f[6]:
                            q=pos
                            a[pos]=mem[j];b[pos]=u[7:]+v[7:]
                            rates['cut']+=int(np.min(b[pos])<0)
                            pos+=1;j+=1
                        tail.append([q,f[2],f[3],f[4]])
                    assert pos>start
                    menus.append(dict(i=i,j=step,code=key,g=g1,f=tail,split=r[i]['split'],role=rec['role']))
                    rates[str(r[i]['split'])]+=1
                p+=n
            assert p==len(rec['F'])
        assert j==len(mem)
    assert pos==len(a) and len(menus)==41804
    visits.sort()
    assert [v[0] for v in visits]==list(range(len(r)))
    print(rates)
    save('visits.gz',visits)
    save('menus.gz',menus)
    save('features.f32',a.tobytes())
    save('hist.i32',b.tobytes())
    splits=[]
    for split in (0,1):
        ids=[i for i,m in enumerate(menus) if m['split']==split]
        splits.append(sorted(ids,key=lambda i:number('shuffle4',i)))
    save('orders.gz',splits)
def bank():
    return get('menus.gz'),get('visits.gz'),get('orders.gz')
def votes():
    return np.memmap(OUT/'hist.i32',dtype='<i4',mode='r').reshape(-1,16)
def features():
    return np.memmap(OUT/'features.f32',dtype='<f4',mode='r').reshape(-1,373)
if __name__=='__main__':pack()
