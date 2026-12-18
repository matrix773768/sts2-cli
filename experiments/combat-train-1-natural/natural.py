"""Separate assets and supervised Jobs for one fixed two-act paired test."""
from pathlib import Path
import sys
HERE_N=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE_N.with_name('combat-train-1')))
from session import *
sys.path.insert(0,str(HERE_N))
ROOT=R.parents[1]/'combat-train-1-natural/main'
RES=HERE_N/'results'
BASE_ID='c54d7a947b3498c6e249d432e99a51e6d19f47be'
NAME='26121803-W40-TD'
PLAN=ROOT/'plan.json.gz'
START_N=datetime.fromisoformat('2026-12-18T14:27:20+08:00')
END_N=START_N+timedelta(hours=3)
SPEC=HERE_N/'natural.py'
rp_table12.RES=RES
for m in (d,d.base,d.base.env,d.base.infra):
    m.JOB,m.HERE,m.HEAD,m.START,m.END,m.FLOOR,m.CONTRACT=ROOT,HERE_N,BASE_ID,START_N,END_N,105000000000,SPEC
def check_now():
    assert now()<END_N-timedelta(minutes=3) and power() and free()>105000000000
    assert not any((ROOT/k).exists() for k in ('closed.json','stop.json'))
def check_parent():
    identity()
    a=P/'archive.json';assert sha(a)=='9bec1a8d0d8aecb531fc9cb71815de6e5fb382161500ea9ba9b1437d45e37313'
    v=read(a)
    assert read(open_pin(v['closed']))==v['index']
    for file,h in v['source'].items():assert sha(REPO/file)==h
    assert sha(P/'choices.json')==v['light']['choices.json'][1]
    assert pin(REG)==read(LOCK)['registry']
    return v
def version():return {name:sha(HERE_N/name) for name in ('natural.py','rp_assign_n.py','rp_pairs.py')}
def dispatch():
    check_now();check_parent()
    module=sys.argv[1];assert module in ('rp_assign_n','rp_pairs','rp_read_n','rp_check_n')
    if not (ROOT/'start.json').exists():
        assert module=='rp_assign_n' and subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()==BASE_ID
        put(ROOT/'start.json',dict(head=BASE_ID,contract=sha(SPEC),policy=sha(POLICY),at=now().isoformat(),free=free(),mono=time.monotonic()))
    def monitor(m,title):
        v=m.sample()
        if (v['free_bytes']<=105000000000 or v['power']['ac']!=1) and not (ROOT/'stop.json').exists():
            put(ROOT/'stop.json',dict(at=now().isoformat(),module=title))
        return v
    d.base.sample=monitor
    d.base.main(*sys.argv[1:])
if __name__=='__main__':dispatch()
