"""Immutable assignments for pilot, boss and growth. No path into a prior producer."""
from base import *
from functools import lru_cache
import numpy as np
SIZES={'pilotB':256,'pilotG':512,'test':32,'B':945*8,'G':4*128*8*4}
def pins():
    import archive8,single
    from sources import manifest
    manifest()
    archive8.references()
    z=load(U/'closed.json')
    for p,h in z['repo'].items():
        data=(R/p).read_bytes()
        assert hashlib.sha256(data.replace(b'\r\n',b'\n') if p.startswith('docs/') else data).hexdigest()==h,p
    assert load(OUT/'learning-lock.json')['steps']==8192
    assert digest(U/'models/main/frozen.json')==WEIGHT
    frozen=load(U/'models/main/frozen.json')
    for r in frozen['nets']:assert r['step']==8192 and digest(U/r['path'])==r['sha']
    assert len(frozen['nets'])==3
    return dict(parent=PRIOR,config=digest(CFG),network=WEIGHT,source=single.binaries(),
        weights={q['seed']:q['ema'] for q in frozen['nets']},protocol={f:digest(OUT/(f+'.json')) for f in
        ['registration','protocol','amendment-1','amendment-2','learning-lock','trained','confirmation-lock','closed']})
def allocation():
    import keys8
    from od_ids import canon
    seen=set(load(CO/'reserved.json.gz'))
    for f in ['prior','reservation']:
        for x in load(U/(f+'.json'))['reserved']:seen.update((x['low32'],x['seed']))
    for a in [2017100000,2018100000,2019100000,2020100000,2021100000]:seen.update(range(a,a+310000))
    seen.update(range(2111100000,2111101000))
    seen.update(x%2**32 for x in range(8800320321,8800320421))
    seen.update(map(int,keys8.table().astype(np.uint32).flatten()))
    start=len(seen)
    data={};blocked=0
    for grp,n in SIZES.items():
        rows=data[grp]=[]
        gen=rng('keys',grp)
        while len(rows)<n:
            seed=gen.randrange(1,2**31)
            key=gen.getrandbits(64)
            alias=canon(seed)['low32']
            ids={seed,alias,key%2**32}
            if not all(ids) or len(ids)!=3 or not seen.isdisjoint(ids):
                blocked+=1
                continue
            seen.update(ids)
            rows.append([seed,key,alias])
    return dict(before=start,after=len(seen),blocked=blocked,pairs=data)
@lru_cache(None)
def keys(g):
    p=RES/'keys.json.gz'
    assert digest(p)==load(RES/'registration.json')['keys']
    return [q[:2] for q in load(p)['pairs'][g]]
def register(mode):
    p=RES/'keys.json.gz'
    pin=pins()
    z=allocation()
    if mode=='register':
        save(p,z)
        put(RES/'registration.json',dict(pins=pin,keys=digest(p),domains=SIZES,prior=z['before'],rejected=z['blocked']))
    assert load(p)==z and sig(load(RES/'registration.json')['pins'])==sig(pin)
    print('validated',SIZES,z['blocked'],stamp())
if __name__=='__main__':supervise(register)
