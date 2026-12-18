"""TRAIN-1 has its own clock, task roots and admission checks. DATA-1 is read only."""
from pathlib import Path
import sys,os,time,hashlib,gzip,shutil,io,subprocess,traceback,csv
from datetime import datetime,timedelta
from collections import Counter,defaultdict
T=Path(__file__).resolve().parent
PREV=T.with_name('combat-td-1')
sys.path.insert(0,str(PREV))
import night as legacy
from night import (read,put,obj,put_np,atomic,packed,open_pin,sig,sha,pin,power,free,orjson,
                   REPO,ASSET,POLICY,X,TIERS,np,d,HEAD as PARENT)
import rp_table12,rp_meter12
R=X.parents[1]/'combat-train-1/main'
J=R/'managed'
P=T/'results'
META=read(R/'start.json')
START=datetime.fromisoformat(META['start'])
END=datetime.fromisoformat(META['end'])
CUT=END-timedelta(minutes=20)
DOC=REPO/'docs/combat-train-1-contract.md'
RELEASE=X/'catalog/release.json'
B40=read(POLICY)['b40']
REG=R/'domains.json.gz'
LOCK=R/'locked.json'
SEEDS=(26121801,26121802,26121803)
ARMS=('W40-MC','W40-TD','W160-MC','W160-TD')
NAMES=tuple(f'{s}-{a}' for s in SEEDS for a in ARMS)
for mod in (d,d.base,d.base.env,d.base.infra):
    mod.JOB,mod.HERE,mod.START,mod.END=J,T,START,END
    mod.FLOOR=105000000000
d.CONTRACT=d.base.CONTRACT=DOC
d.HEAD=d.base.HEAD=META['head']
rp_table12.RES=P
rp_meter12.JOB=R;rp_meter12.HERE=T
from rp_table12 import emit,table
sys.path[:0]=[str(T),str(T/'reference')]
def elapsed():return time.monotonic()-META['mono']
def now():return datetime.now(START.tzinfo)
def remain():return min((END-now()).total_seconds(),10800-elapsed())
def guard(reserve=2500000000,late=False):
    assert remain()>(165 if late else 1200) and power()
    assert not any((r/k).exists() for r in (R,J) for k in ('stop.json','closed.json'))
    assert free()>max(105000000000,102000000000+reserve)
def identity():
    assert META['head']=='11a732a9bf6d08ada534b04530f9d2c6ef043e5e' and META['clean']
    assert sha(POLICY)=='8833d1c57bc553f31c9f96a2a8f9960481f1ae06569a44b87e6798c845b97973'
    assert sha(RELEASE)=='796f8cd337c56e53343c38c6918b6acfd4965ee8198e2fa555970f64dd12bd9a'
    assert sha(X/'closed.json')=='9363b02951a59b1adc353c316c556386b3d1a089ab66daab7783320ca9c0d336'
    assert sha(PREV/'results/archive.json')=='bd49623d89fc13116e1ea67ed05c8dd7407a26687cfd211f4f94d6e08429777b'
    for name,h in META['files'].items():assert sha(DOC if name.endswith('.md') else T/'reference'/name)==h
    for name,h in read(PREV/'results/archive.json')['source'].items():
        if not name.endswith('.md'):assert sha(PREV/name)==h
    open_pin(B40)
def stamp():return dict(time=now().isoformat(),elapsed=elapsed(),free=free())
def stable(p,x):
    if p.exists():
        assert packed(obj(p))==packed(x),p
        return pin(p)
    return put(p,x)
def code():return {p.name:sha(p) for p in T.glob('*.py')}
def verify_code(src):
    for name,h in src.items():assert sha(T/name)==h,(name,h)
def dispatch():
    module=sys.argv[1]
    assert module.startswith('rp_') and (T/(module+'.py')).is_file()
    late=module in ('rp_monitor','rp_stats','rp_validate','rp_cold','rp_report','rp_menu','rp_replay')
    identity();guard(late=late)
    base=d.base
    if not (J/'start.json').exists():
        assert module=='rp_monitor'
        put(J/'start.json',dict(**META,contract=sha(DOC),policy=sha(POLICY)))
    base.END=END if late else CUT+timedelta(minutes=3)
    def sample(m,k):
        v=m.sample()
        if (v['free_bytes']<=105000000000 or v['power']['ac']!=1) and not (J/'stop.json').exists():
            put(J/'stop.json',dict(module=k,free=v['free_bytes'],at=now().isoformat()))
        return v
    base.sample=sample
    base.main(*sys.argv[1:])
if __name__=='__main__':dispatch()
