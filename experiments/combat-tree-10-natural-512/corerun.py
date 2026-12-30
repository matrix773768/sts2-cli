"""Dedicated, immutable records for the paired full-run comparison."""
import sys,os
from pathlib import Path
HERE_RUN=Path(__file__).resolve().parent
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
sys.path.insert(1,str(HERE_RUN.parent/'combat-tree-10'))
import local10 as ten
from local10 import *
HOME=HERE_RUN
OUT=LOG/HOME.name/'run01'
DOC=ROOT/'docs'/HOME.name
HEAD='b26aaa390509223455111d72d5cd29c5c9b9ec0d'
TEN='2e13d9ddf1110e91ac87d9ae59bd5b0ca84d2158d8d03da995aab7dfca926dbd'
FROZEN='56055f7644a8a32886d0d5b9e8bbd4e02275de570f98e051787f29df85cb1dfd'
def verify():
    assert git('rev-parse','HEAD')==HEAD and git('branch','--show-current')==BRANCH
    assert digest(ten.OUT/'closed.json')==TEN and digest(ten.OUT/'freeze.json')==FROZEN
    assert digest(ROOT/'configs/rep-outer-official.json')==nine.get('start.json')['config']
    assert get_config()==ten.get('start.json')['official']
    f=ten.get('freeze.json')
    assert f['tag']=='confirm1'and f['cfg']['cap']==192
    assert all(digest(ten.HOME/k)==v for k,v in f['binds']['files'].items())
    exe=f['binds']['exe'];assert digest(LOG.parent/exe['path'])==exe['sha256']
def get_config():
    return read(ROOT/'configs/rep-outer-official.json')
def guard(start=False):
    s=watch()
    assert s['ac']==1 and s['ram']>=4e9 and s['free']>(75e9 if start else 72e9),s
    assert not (OUT/'closed.json').exists() and not (OUT/'hold').exists()
    return s
def get(key):return read(OUT/key)
def save(key,v):
    guard()
    p=OUT/key
    assert p==p.resolve()and OUT in p.parents and not p.exists(),p
    write(p,v)
    return digest(p)
def report(name,v):
    p=DOC/name
    assert p.resolve()==p and p.parent==DOC
    write(p,csvbytes(v) if isinstance(v,list) else v)
def livework():
    p=OUT/f'w{time.time_ns():x}'
    assert p==p.resolve()and not p.exists()
    return p
def pins():
    return {p.name:digest(p)for p in sorted(HOME.glob('*'))if p.is_file()}
def registry():
    import register8 as reg
    assert digest(reg.hist.BITS)==read(reg.hist.GATE)['file']['hash']
    occ=reg.hist.BITS.read_bytes()
    panel=read(PANEL/'registry.json')
    assert digest(PANEL/'registry.json')==read(PANEL/'closed.json')['private']['registry.json'][1]
    deny,_=reg.ids.audit_deny(panel,LOG/'combat-night-20261224/run01/roles.gz')
    for z in panel['plan']:deny.update(reg.ids.four(z))
    for path,sig in [(old.OUT,'89131a950727a45fc77ef88f29ea72ad75a6f69f73fb4f06ff797a0df2ab2e78'),
                     (nine.OUT,'3a0d3d25675bdfa42b8389b922afa664ade080c10f0a752e10de3eea053c474e'),
                     (ten.OUT,'22826ea3a80dfa32cd391e933ce73074c8769d2e09ecabd30ec82f97707aeaad')]:
        assert digest(path/'registry.json')==sig
        for group in read(path/'registry.json')['worlds'].values():
            for z in group:deny.update(reg.ids.four(z))
    worlds={};seen=set();n=0
    for role,k in [('trial',4),('paired',512)]:
        rows=[]
        while len(rows)<k:
            x=sha(f'full/tree10/512/{n}'.encode());n+=1
            z=reg.ids.remap(3700000000+int(x[:16],16)%12000000)
            keys=reg.ids.four(z)
            if len(keys)!=4 or keys&deny or keys&seen:continue
            if any(t<2**21 or reg.hist.occupied(occ,t)for t in (z['seed'],z['low32'])):continue
            seen.update(keys);rows.append(z)
        worlds[role]=rows
    assert len(seen)==4*516
    return dict(worlds=worlds,n=n,denied=len(deny),occupancy=digest(reg.hist.BITS),
          rule='Independent A10 two-act natural worlds. Four engineering cases, then 512 paired P@192 and TREE10 confirm1 starts. P2 outer. No selection, replacement, or policy fallback.')
def start():
    verify();guard(True)
    sys.path.insert(1,str(ROOT/'engine'))
    from OuterRoute.session import validate
    cfg=validate(get_config())
    assert all(digest(LOG.parent/cfg[k]['path'])==cfg[k]['sha256']for k in ('actor','value','collector'))
    assert not git('diff','--cached','--name-only')
    reg=registry()
    if not (OUT/'registry.json').exists():save('registry.json',reg)
    assert reg==get('registry.json')
    write(OUT.parent/'reserved.json',dict(plan=reg['rule'],worlds=reg['worlds'],sha=digest(OUT/'registry.json')))
    info('start',len(reg['worlds']['paired']),reg['n'],save('start.json',dict(at=now(),head=HEAD,pins=pins(),initial=git('status','--short'),
        config=digest(ROOT/'configs/rep-outer-official.json'),registry=digest(OUT/'registry.json'),policy=FROZEN,
        original=ten.get('freeze.json')['cfg'],power=watch(),outer=cfg)))
if __name__=='__main__':start()
