"""EXPLORE-0 never dispatches to a prior task's supervisor or writes an old store."""
from pathlib import Path
import sys
CE=Path(__file__).resolve().parent
sys.path.insert(0,str(CE.with_name('combat-train-1')))
from session import *
sys.path.insert(0,str(CE))
NAT=T.with_name('combat-train-1-natural')
Z=R.parents[1]/'combat-explore-0/main'
OUT=CE/'results'
SPEC=CE/'COMBAT-EXPLORE-0.md'
BASE_E='5b576cb704e0cf54682a1152a481769cdfdcd945'
BEGIN=datetime.fromisoformat('2026-12-18T15:23:40+08:00')
FINISH=BEGIN+timedelta(minutes=60)
STOP=FINISH-timedelta(minutes=10)
W='26121803-W40-TD'
WEIGHT=read(NAT/'results/plan.json')['weight']
rp_table12.RES=OUT
for m in (d,d.base,d.base.env,d.base.infra):
    m.HERE,m.JOB,m.HEAD,m.START,m.END,m.FLOOR,m.CONTRACT=CE,Z,BASE_E,BEGIN,FINISH,105000000000,SPEC
def physical():
    identity()
    assert sha(SPEC)=='88bd74490a8a7298daf75456c11d01d8e1e35ddfac3d5e76c720816406ce9068'
    assert read(P/'choices.json')['selection'][W]==WEIGHT and WEIGHT['step']==30720
    assert WEIGHT['hash']=='45c6a9c5f59f9c0257c990f81254a11367d89f509bf22d515e9988f8a10edc96'
    assert WEIGHT['ckpt']['sha256']=='b1db99ae3422c7e60a95fcc774d2f68e0a49ae88605b397d996d6fad4eacca7a'
    open_pin(WEIGHT['ckpt'])
    assert sha(P/'archive.json')=='9bec1a8d0d8aecb531fc9cb71815de6e5fb382161500ea9ba9b1437d45e37313'
    for path,h in read(P/'archive.json')['source'].items():assert sha(REPO/path)==h
    cfg=read(POLICY)
    for r in [cfg['engine'],cfg['jb'],cfg['b40'],*cfg['outside'].values()]:assert sha(ASSET/r['path'])==r['sha256']
    for r in obj(REG)['engines']:open_pin(r)
def safe(late=False):
    assert power() and free()>107000000000 and now()<(FINISH-timedelta(seconds=95) if late else STOP)
    assert not any((Z/k).exists() for k in ('stop.json','closed.json'))
def dispatch():
    module=sys.argv[1];assert (CE/(module+'.py')).exists()
    late=module in ('rp_summary','rp_verify','rp_cost','rp_tables','rp_read')
    safe(late);physical()
    if not (Z/'start.json').exists():
        assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()==BASE_E
        put(Z/'start.json',dict(head=BASE_E,branch='research/m1-rep-9d2a',contract=sha(SPEC),policy=sha(POLICY),
           start=BEGIN.isoformat(),deadline=FINISH.isoformat(),clock=now().isoformat(),free=free(),ac=power(),mono=time.monotonic(),
           weight=WEIGHT,engines=obj(REG)['engines'],catalog=pin(RELEASE)))
    d.base.END=FINISH+timedelta(minutes=2) if late else STOP+timedelta(minutes=5)
    def sample(m,title):
        v=m.sample()
        if (v['free_bytes']<=107000000000 or v['power']['ac']!=1) and not (Z/'stop.json').exists():
            put(Z/'stop.json',dict(module=title,at=now().isoformat()))
        return v
    d.base.sample=sample
    d.base.main(*sys.argv[1:])
if __name__=='__main__':dispatch()
