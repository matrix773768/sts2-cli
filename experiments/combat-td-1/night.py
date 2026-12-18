"""Isolate COMBAT-TD-1 storage and jobs. Legacy handlers are never launched."""
from pathlib import Path
import os,sys,time,shutil,subprocess,ctypes,gzip,io
from collections import Counter,defaultdict
from datetime import datetime,timedelta
HERE=Path(__file__).resolve().parent
A=HERE.with_name('m1-rep-22-act2-1')
A0=A.with_name('m1-rep-22-act2-0')
R12=HERE.with_name('outer-replay-12')
sys.path.insert(0,str(R12))
import domain12 as d
from domain12 import orjson,REPO,ASSET,POLICY,sha,pin,open_pin,sig,read,power
D=ASSET/'experiment-logs/rep22-act2-1'
D0=D.with_name('rep22-act2-0')
L1=D/'l1-v1'
JOB=D.with_name('combat-td-1')/'night'
META=read(JOB/'start.json')
START=datetime.fromisoformat(META['start'])
AMEND=read(JOB/'amendment.json')
CUTOFF=datetime.fromisoformat(AMEND['production_stop'])
X=JOB.parents[1]/'combat-data-1/night'
OS1=X.parents[1]/'outer-search-1/night01'
END=datetime.fromisoformat(META['end'])
HEAD='9fb8358369ab1bd63f8ad8b8a21214fdf85961d3'
CONTRACT=REPO/'docs/combat-td-1-night.md'
HARD=100_000_000_000
STOP=105_000_000_000
for mod in (d,d.base,d.base.env,d.base.infra):
    mod.JOB,mod.HERE,mod.START,mod.END=JOB,HERE,START,END
    mod.FLOOR=103_000_000_000
d.CONTRACT=d.base.CONTRACT=CONTRACT
d.HEAD=d.base.HEAD=HEAD
d.CUTOFF=CUTOFF
d.DRAIN=END-timedelta(minutes=5)
from rp_meter12 import measure
from rp_table12 import RES,emit,array,table,publish
import numpy as np
sys.path[:0]=[str(HERE),str(A),str(A0)]
for key in ['TP8_ARM','TP8_AUDIT','TP71_TRACE','TP71_QUEUE','TP6_MODE','TP2_MODE']:os.environ.pop(key,None)
TIERS=('Elite','Boss')
SEEDS=(22122001,22122002,22122003)
LOCK=JOB/'design/locked.json'
def now():return datetime.now(START.tzinfo)
def elapsed():return time.monotonic()-META['mono']
def free():return shutil.disk_usage(ASSET).free
def gate(reserve=0,late=False):
    limit=END-timedelta(minutes=4) if late else CUTOFF
    f=free()
    assert f>max(STOP,HARD+3_000_000_000+reserve),f
    assert power() and not (JOB/'stop.json').exists()
    assert now()<limit and elapsed()<(limit-START).total_seconds()
    assert not (JOB/'closed.json').exists()
    return f
def obj(path):
    b=path.read_bytes()
    return orjson.loads(gzip.decompress(b) if path.suffix=='.gz' else b)
def packed(x):return orjson.dumps(x,option=orjson.OPT_SORT_KEYS|orjson.OPT_SERIALIZE_NUMPY|orjson.OPT_NON_STR_KEYS)
def atomic(f,b):
    assert not f.exists(),f
    f.parent.mkdir(parents=True,exist_ok=True)
    tmp=f.with_name(f.name+'.'+str(time.time_ns())+'.stage')
    with tmp.open('xb') as v:
        v.write(b);v.flush();os.fsync(v.fileno())
    tmp.rename(f)
    return pin(f)
def put(f,x):
    b=packed(x)
    return atomic(f,gzip.compress(b,compresslevel=2,mtime=0) if f.suffix=='.gz' else b)
def put_np(f,**x):
    buf=io.BytesIO();np.savez_compressed(buf,**x)
    return atomic(f,buf.getvalue())
def fixed():
    assert HEAD==META['head'] and META['clean']
    assert sha(CONTRACT)==META['contract']=='e57403ad0ca82f4062157c09788dddf1950ddbd81b0a542d1d7d17ca2671b348'
    assert sha(POLICY)==META['policy']=='8833d1c57bc553f31c9f96a2a8f9960481f1ae06569a44b87e6798c845b97973'
    assert sha(A/'archive.json')=='b37308e55e0b3a20c1539dea42c047449f8910cc6a7e02d742e8e8517d3ab068'
    assert all(sha(REPO/k)==h for k,h in META['hashes'].items())
    assert set(META['volumes'].values())=={JOB.drive}
    assert read(POLICY)['id']=='B2-NBC'
    open_pin(read(POLICY)['b40'])
def dispatch():
    name=sys.argv[1]
    assert name.startswith('rp_') and (HERE/(name+'.py')).is_file()
    late=name in ('rp_watch','rp_datawatch','rp_verify','rp_read','rp_report','rp_stats','rp_cases','rp_audit','rp_finish',
                  'rp_smoke','rp_catalog','rp_seal','rp_profile','rp_effects','rp_proof','rp_review')
    fixed()
    gate(1500000000,late)
    base=d.base
    base.END=(END-timedelta(minutes=5) if late else CUTOFF)+timedelta(minutes=3)
    def observe(m,k):
        r=m.sample()
        if (r['free_bytes']<=103000000000 or r['power']['ac']!=1) and not (JOB/'stop.json').exists():
            base.save(JOB/'stop.json',dict(at=now().isoformat(),module=k,sample=r))
        return r
    base.sample=observe
    base.main(*sys.argv[1:])
if __name__=='__main__':dispatch()
