"""OUTER-EXPLORE-0 never dispatches to a prior task's supervisor or writes an old store."""
from pathlib import Path
import sys
CE=Path(__file__).resolve().parent
sys.path.insert(0,str(CE.with_name('combat-train-1')))
from session import *
sys.path.insert(0,str(CE))
OLD=CE.with_name('combat-explore-0')
OZ=R.parents[1]/'combat-explore-0/main'
Z=R.parents[1]/'outer-explore-0/main'
OUT=CE/'results'
SPEC=CE/'OUTER-EXPLORE-0.md'
BASE_E='03eff05629f6f78bab663bc12d390eac58937058'
BEGIN=datetime.fromisoformat('2026-12-18T16:36:15+08:00')
FINISH=BEGIN+timedelta(minutes=60)
STOP=FINISH-timedelta(minutes=10)
A='RuptureCard';B='InfernoCard';AB=(A,B)
PLAN=X/'design/fresh.json'
def anon(s):return sig(['OE0-id',s])[:16]
def rank(s):return sig(['OE0-run-v1',s])
def fast(ref):return orjson.loads(gzip.decompress(open_pin(ref).read_bytes()))
rp_table12.RES=OUT
for m in (d,d.base,d.base.env,d.base.infra):
    m.HERE,m.JOB,m.HEAD,m.START,m.END,m.FLOOR,m.CONTRACT=CE,Z,BASE_E,BEGIN,FINISH,105000000000,SPEC
def physical():
    identity()
    assert sha(SPEC)=='6829a1f64e31a7abaf65d44585affebe22ad09aa1b5f6684a2d89347f54124ba'
    assert sha(PLAN)=='8d14f16c606c58374991814d2f26ed7fd2ef35822f6b92eee656fe25ae4a1816'
    assert sha(OZ/'closed.json')=='3297216114db8f9a0975ff24d74818874dcd422de2d6224350239225d8defd17'
    for p,h in read(OZ/'closed.json')['source'].items():
        if p.endswith(('.py','.rs')):assert sha(REPO/p)==h
    plan=read(PLAN)
    assert plan['policy']==sha(POLICY) and 'Legacy-A2' in plan['execution']
    for ref in plan['engines'].values():
        if isinstance(ref,dict):open_pin(ref)
    cfg=read(POLICY)
    for r in [cfg['engine'],cfg['jb'],cfg['b40'],*cfg['outside'].values()]:assert sha(ASSET/r['path'])==r['sha256']
    for r in obj(REG)['engines']:open_pin(r)
def safe(late=False):
    assert power() and free()>107000000000 and now()<(FINISH-timedelta(seconds=95) if late else STOP)
    assert not any((Z/k).exists() for k in ('stop.json','closed.json'))
def dispatch():
    module=sys.argv[1];assert (CE/(module+'.py')).exists()
    late=module in ('rp_summary','rp_verify','rp_tables','rp_check','rp_report','rp_stats')
    safe(late);physical()
    if not (Z/'start.json').exists():
        assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()==BASE_E
        put(Z/'start.json',dict(head=BASE_E,branch='research/m1-rep-9d2a',contract=sha(SPEC),policy=sha(POLICY),
           start=BEGIN.isoformat(),deadline=FINISH.isoformat(),clock=now().isoformat(),free=free(),ac=power(),mono=time.monotonic(),
           plan=pin(PLAN),parent=pin(OZ/'closed.json'),engines=read(PLAN)['engines'],catalog=pin(RELEASE)))
    d.base.END=FINISH+timedelta(minutes=2) if late else STOP+timedelta(minutes=5)
    def sample(m,title):
        v=m.sample()
        if (v['free_bytes']<=107000000000 or v['power']['ac']!=1) and not (Z/'stop.json').exists():
            put(Z/'stop.json',dict(module=title,at=now().isoformat()))
        return v
    d.base.sample=sample
    d.base.main(*sys.argv[1:])
if __name__=='__main__':dispatch()
