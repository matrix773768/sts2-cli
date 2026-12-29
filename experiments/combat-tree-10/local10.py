"""TREE-10. Exclusive output directory, signed parent, fixed and fresh panels."""
from pathlib import Path
import sys
HOME=Path(__file__).resolve().parent
sys.path.insert(1,str(HOME.parent/'combat-tree-9'))
from local9 import *
import local9 as nine
HIST=nine.OUT
OUT=LOG/HOME.name/'run01'
DOC=ROOT/'docs'/HOME.name
HEAD='f5ad70e3ce30c90b5737a6c2c61445d23c43e538'
PARENT='c63e5f20e312d170ec5f7e11523f671c23a5f273cf036fb9ae2bcd6a677d281e'
N=576
def guard(start=False):
    z=watch()
    assert z['free']>(75 if start else 72)*10**9 and z['ac']==1 and z['ram']>=4*10**9,z
    assert not any((OUT/k).exists() for k in ('hold','closed.json'))
    return z
def verify():
    assert git('rev-parse','HEAD')==HEAD and git('branch','--show-current')==BRANCH
    assert digest(HIST/'closed.json')==PARENT
    assert digest(HIST/'a4/allocation.json')=='de4de134d66bc8b1e7932ab4a0ce97cca451550017877a4ee5eae03e55e5b30c'
    assert digest(HIST/'a4/freeze.json')=='d9af15404e3e3fbe1588169d7eb4efa222b68bdae76da9b0db0c2db6936145ce'
    assert digest(ROOT/'configs/rep-outer-official.json')==nine.get('start.json')['config']
def save(key,obj):
    guard()
    p=OUT/key
    assert OUT in p.parents and p.resolve()==p and not p.exists(),p
    write(p,obj)
    return digest(p)
def get(k):return read(OUT/k)
def registration():
    import register8 as reg
    assert digest(reg.hist.BITS)==read(reg.hist.GATE)['file']['hash']
    bits=reg.hist.BITS.read_bytes()
    p=read(PANEL/'registry.json')
    assert digest(PANEL/'registry.json')==read(PANEL/'closed.json')['private']['registry.json'][1]
    deny,_=reg.ids.audit_deny(p,LOG/'combat-night-20261224/run01/roles.gz')
    for z in p['plan']:deny.update(reg.ids.four(z))
    for directory,h in [(old.OUT,'89131a950727a45fc77ef88f29ea72ad75a6f69f73fb4f06ff797a0df2ab2e78'),
                        (HIST,'3a0d3d25675bdfa42b8389b922afa664ade080c10f0a752e10de3eea053c474e')]:
        assert digest(directory/'registry.json')==h
        for group in read(directory/'registry.json')['worlds'].values():
            for z in group:deny.update(reg.ids.four(z))
    seen=set(); rows=[]; j=0
    while len(rows)<N:
        key=sha(f'tree10/confirm/{j}'.encode());j+=1
        z=reg.ids.remap(3660000000+int(key[:16],16)%12000000); aliases=reg.ids.four(z)
        if len(aliases)!=4 or aliases&deny or aliases&seen:continue
        if any(v<2**21 or reg.hist.occupied(bits,v) for v in (z['seed'],z['low32'])):continue
        seen.update(aliases);rows.append(z)
    return dict(worlds=dict(fresh=rows),tested=j,rejected=j-len(rows),past=len(deny),
      rule='Legacy TREE9 physical 2304, reference G on same 316, no tuning. Independently repeat first 256 completed P2 entries per cell (within donor occurrence then donor index), include deaths, no replacements. Fixed W-safe P@192 paired win and settled hp, donor cluster bootstrap on each panel. Failures in denominator. Dev TREE8 only. No slot identity in policy.')
def init():
    verify(); guard(True)
    assert not git('diff','--cached','--name-only')
    st=nine.get('start.json')
    sys.path.insert(1,str(ROOT/'engine'))
    from OuterRoute.session import validate
    config=validate(read(ROOT/'configs/rep-outer-official.json'))
    assert config==st['official']
    for k in ('actor','collector','value'):assert digest(LOG.parent/config[k]['path'])==config[k]['sha256']
    if not (OUT/'start.json').exists():
        info('start',save('start.json',dict(head=HEAD,previous=PARENT,at=now(),resources=guard(),official=config,branch=BRANCH,initial=git('status','--short'))))
    data=registration()
    if not (OUT/'registry.json').exists():save('registry.json',data)
    assert data==get('registry.json')
    h=digest(OUT/'registry.json')
    if not (OUT.parent/'reserved.json').exists():write(OUT.parent/'reserved.json',dict(sha=h,worlds=data['worlds'],plan=data['rule']))
    info('registered',N,h,guard())
if __name__=='__main__':init()
