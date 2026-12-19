"""Append to CO1's cumulative native world registry. Every old master collision is also a low32 collision."""
from od_build import *
import gzip,orjson
sys.path.insert(0,str(D.with_name('combat-order-1')))
from rp_ids_co import canon,sig
def loadz(p):
    return orjson.loads(gzip.decompress(p.read_bytes()))
def reserve(target,name,roles,source):
    check(target)
    prev=loadz(CO/'reserve.json.gz')
    seen=set(loadz(CO/'reserved.json.gz'))
    assert all(canon(x['seed'])==x and {x['seed'],x['low32']}<=seen for x in prev['reserved'])
    seen.update(range(2017100000,2017410000))
    if source:
        src=json.loads(source.read_bytes())
        for x in src['reserved']:seen.update((x['seed'],x['low32']))
        seen.update(range(2018100000,2018410000))
    start=len(seen)
    items=[]
    blocked=[]
    groups={}
    for role,(n,m) in roles.items():
        group=groups[role]=[]
        for seed in sorted(range(n,n+m+800),key=lambda s:sig([name,'blind',role,s])):
            item=canon(seed)
            assert int(item['master'])%(2**32)==item['low32']
            if seed in seen or item['low32'] in seen or item['low32']==seed:
                blocked.append([role,seed])
                continue
            seen.update((item['low32'],seed))
            items.append(item)
            group.append(seed)
            if len(group)==m:break
        assert len(group)==m
    for field in prev['keys']:
        assert len({x[field] for x in items})==len(items)
    print(len(items),start,len(blocked),flush=True)
    put(target/'reservation.json',dict(roles=groups,reserved=items,blocked=blocked,prior=start,salt=name,
        base=digest(CO/'reserve.json.gz'),history=digest(CO/'reserved.json.gz'),append=digest(source) if source else None))
if __name__=='__main__':
    reserve(Y,'ODP1-v1',dict(parity=(2018100000,8),pilot=(2018110000,32),confirm=(2018200000,2048)),None)
