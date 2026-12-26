"""MATH-1 local namespace. Parent modules supply only readers and pure rules."""
from pathlib import Path
import sys,os,io,platform,random,statistics,traceback
for name in ['MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS']:
    os.environ[name]='1'
HERE=Path(__file__).resolve().parent
for d in ('combat-optimal-5','panel-access-1','outer-replay-0'):
    sys.path.append(str(HERE.parent/d))
import access
from rp_worlds import identity
from opt import *
from resource5 import ram
from metrics import meter
M=L/'combat-math-1/run01'
MD=R/'docs/combat-math-1'
KIT1=W/'CombatLab25/kit/COMBAT-MATH-1'
sys.path.append(str(KIT1))
import math1
assert __debug__ and HERE==R/'experiments/combat-math-1'
def safe1(estimate=2e9):
    free=shutil.disk_usage(M).free
    assert free>=70e9+estimate and ram()[1]>3.9e9,(free,ram())
    assert not (M/'closed.json').exists()
    return free
def put1(name,v):
    p=M/name
    safe1()
    assert (M in p.parents or MD in p.parents) and p==Path(str(p.resolve()).removeprefix('\\\\?\\'))
    p.parent.mkdir(exist_ok=True,parents=True)
    b=v if isinstance(v,bytes) else raw(v)
    if p.suffix=='.gz':b=gzip.compress(b,compresslevel=3,mtime=0)
    if p.exists():assert p.read_bytes()==b,p
    else:
        t=p.with_name(p.name+'.'+str(time.time_ns())+'.part')
        with t.open('xb') as f:f.write(b)
        t.rename(p)
    return sha(b)
def csv1(file,items):
    buf=io.StringIO()
    writer=csv.DictWriter(buf,list(items[0]),lineterminator='\n')
    writer.writeheader();writer.writerows(items)
    return put1(file,buf.getvalue().encode())
def initial():
    p=M/'initial.json'
    assert hashfile(p)==hashfile(MD/'INITIAL.json')
    return read(p)['initial']
def frozen():
    f=read(M/'freeze.json')
    assert hashfile(M/'freeze.json')==hashfile(MD/'LOCK.json') and f['freeze']['initial_sha256']==hashfile(M/'initial.json')
    return f['freeze']
def authorized(part):
    assert part in ('build','probe')
    if part=='probe':frozen()
    dev=access.load_dev()
    reg=initial()['panel_audit_and_splits']
    assert reg['split']==hashfile(M/'panel-split.csv') and reg['access']==hashfile(Path(access.__file__))
    entries={r['entry']:r for r in math1.read(M/'panel-split.csv')}
    def guard1(r):
        k,w=r['entry_key'],r['world_key']
        access.require_dev(dev,k,w)
        assert entries[k]==dict(entry=k,world_key=w,room=r['room'],part=part) and r['act']=='1'
    return dev,entries,guard1
def pool1(domain):
    assert hashfile(M/'seeds.gz')==initial()['alias_exclusions']['sha']
    return read(M/'seeds.gz')[domain]
def newpieces():
    return {p.name:hashfile(p)for p in sorted(HERE.iterdir()) if p.suffix in ('.rs','.py')}
def pinned(lock):
    for file,digest in lock['code_and_cfg']['files'].items():
        assert hashfile(HERE/file)==digest,file
    for path,digest in lock['code_and_cfg']['builds'].items():
        assert hashfile(M/path)==digest,path
    return True
def groupwork(script,jobs):
    t=time.monotonic()
    procs=[subprocess.Popen([sys.executable,'-B','-X','utf8',script,*map(str,job)])for job in jobs]
    codes=[p.wait() for p in procs]
    assert not any(codes),codes
    return time.monotonic()-t
