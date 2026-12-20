"""A domain-separated key pair per condition. Shared within A/C. Search and battle streams differ."""
from bv import *
import numpy as np
from functools import lru_cache
PART={'probe':(0,4096),'training':(4096,164096),'dev':(164096,174096),'panel':(174096,218096)}
def allocate():
    safe()
    seen=set(load(CO/'reserved.json.gz'))
    for f in ['prior','reservation']:
        for r in load(U/(f+'.json'))['reserved']:
            seen.update((r['seed'],r['low32']))
    seen.update(range(2017100000,2017410000));seen.update(range(2018100000,2018410000))
    for a in [2019100000,2020100000,2021100000]:seen.update(range(a,a+120000))
    seen.update(range(2111100000,2111101000))
    seen.update(k%2**32 for k in range(8800320321,8800320421))
    n=max(v[1] for v in PART.values())
    out=[]
    for k in range(n*2):
        j=0
        while True:
            token=int(sig(['BV8/20261219/v2-independent-conditions',k,j])[:16],16)
            v=token%(2**32)
            if v and v not in seen:break
            j+=1
        seen.add(v)
        out.append(token if k%2 else v)
    p=U/'conditions.npy'
    with p.open('xb') as f:np.save(f,np.array(out,dtype=np.uint64).reshape(-1,2),allow_pickle=False)
    put(OUT/'keys.json',dict(domain=PART,rows=n,hash=digest(p),source=digest(U/'reservation.json')))
    print('key pairs',n,stamp())
@lru_cache(1)
def table():
    path=U/'conditions.npy'
    assert digest(path)==load(OUT/'keys.json')['hash']
    return np.load(path,allow_pickle=False,mmap_mode='r')
def keys(part,index):
    a,b=PART[part];assert 0<=index<b-a
    return list(map(int,table()[a+index]))
if __name__=='__main__':allocate()
