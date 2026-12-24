"""Isolated engineering namespace. OD1 and XL remain read-only, including their pause gates."""
import sys,os,time,ctypes,contextlib,subprocess,traceback,shutil,json,csv,io,random,gzip,hashlib,math
from datetime import datetime
from pathlib import Path
from collections import Counter,defaultdict
from functools import lru_cache,partial
from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor
import orjson
HERE=Path(__file__).resolve().parent
ARC=HERE.parent.name=='experiments'
W=HERE.parents[2] if ARC else HERE.parent
R=W/'sts2-rep';E=R/'experiments';F=E/'outer-data-1';D=R/'docs/outer-data-1'
X=R/'docs/combat-deep-1' if ARC else HERE
T=W/'OUTER-DATA-1'; A=Path(os.getenv('STS2_ASSET_ROOT',W/'sts2-assets')).resolve()
L=A/'experiment-logs';Q=L/'combat-deep-1/run01';Y=L/'outer-xl-1/run01'
P3D=R/'docs/combat-por-3';P3Q=L/'combat-por-3/run01'
HEAD='d27458e39f1de4a930938d9b3636e1638a1011b6'
TGHEAD='c27fad407eca57bc4d8c628ff5da685399592e6f'
TARGET=L/'combat-target-diag-1/run01';TD=R/'docs/combat-target-diag-1'
POR2='8b2e31f5ad6f847e2561a999f5d353869d496eae'
START='2026-12-24T18:58:51+08:00'
ZIPHASH='5f73f3c17759fcde3fabf9f8ff286b7617a52dc7e69bced35f1fcf05c19535af'
Z=L/'outer-perf-1/run01';ZE=E/'outer-perf-1';ZD=R/'docs/outer-perf-1'
assert __debug__ and (ARC or HERE.name=='COMBAT-DEEP-1')
sys.dont_write_bytecode=True
P1P=E/'combat-por-1-night';P1D=R/'docs/combat-por-1-night';P1Q=L/'combat-por-1-night/run01'
sys.path[0:0]=[str(HERE),str(P1P),str(F)]
import foundation as od
from foundation import raw,sig,read,sha,fh,path0,health,git,now,bind,resolve,load,U,V,B
assert od.HERE==F and od.ARC and od.W==W and od.R==R
if not ARC:
 for k in ['TEMP','TMP','TMPDIR','TORCH_HOME','XDG_CACHE_HOME','CUDA_CACHE_PATH','TORCHINDUCTOR_CACHE_DIR']:os.environ[k]=str(X/'tmp')
clock=time.perf_counter
def elapsed():return round(time.time()-datetime.fromisoformat(START).timestamp(),3)
def access(p):
 p=path0(p)
 assert not ARC and (Q in p.parents or X in p.parents)
 if Q in p.parents:assert not (Q/'closed.json').exists()
 assert not (X/'SEAL.json').exists()
 return p
def put(p,z,*,level=2,replace=False):
 p=access(p);p.parent.mkdir(exist_ok=True,parents=True)
 b=z if isinstance(z,bytes)else z.encode()if isinstance(z,str)else raw(z)
 if p.suffix=='.gz':b=gzip.compress(b,compresslevel=level,mtime=0)
 if Q in p.parents and len(b)>512000:safe(len(b))
 if p.exists() and not replace:assert p.read_bytes()==b,p
 else:
  q=p.with_name(p.name+'.'+str(os.getpid())+'.'+str(time.time_ns())+'.partial')
  with q.open('xb')as f:f.write(b);f.flush();os.fsync(f.fileno())
  assert fh(q)==sha(b)
  if replace:
   assert p.name in ('progress.json','control.json','pulse.json')
   for i in range(100):
    try:os.replace(q,p);break
    except PermissionError:
     if i==99:raise
     time.sleep(.05)
  else:q.rename(p)
 return sha(b)
def event(name,**kw):
 p=access(Q/'events.jsonl')
 with p.open('ab')as out:
  out.write(raw(dict(at=now(),elapsed=elapsed(),name=name,**kw))+b'\n')
  out.flush();os.fsync(out.fileno())
def table(p,items):
 rows=list(items);assert rows
 o=io.StringIO(newline='');w=csv.DictWriter(o,list(dict.fromkeys(k for row in rows for k in row)),lineterminator='\n')
 w.writeheader();w.writerows(rows);return put(p,'\ufeff'+o.getvalue())

def healthy(z,reserve=0):
 return z['free']-reserve>70.25e9 and z['ram']>=3.9e9 and z['ac']==1
def safe(reserve=0):
 z=health()
 if not healthy(z,reserve):raise RuntimeError(('resources',z))
 assert not read(B/'owner.json') and read(B/'status.json')['state']=='error'
 assert read(Y/'control.json')['action']=='pause'and (U/'closed.json').is_file()
 return z
def paused():return (Q/'control.json').exists()and read(Q/'control.json')['action']=='pause'
def pause(reason):
 put(Q/'control.json',dict(at=now(),action='pause',reason=reason,request=time.time_ns()),replace=True)
@contextlib.contextmanager
def writer():
 import msvcrt
 assert not ARC
 Q.mkdir(parents=True,exist_ok=True)
 with access(Q/'writer.lock').open('a+b')as f:
  f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
  try:yield
  finally:f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)

def verify():
 j=read(Q/'identity.json')
 assert fh(Q/'identity.json')==(Q/'identity.sha256').read_text().strip()==fh(X/'identity.json')
 assert j['head']==git('rev-parse','HEAD')==HEAD
 for n,h in j['pins'].items():assert fh(W/n)==h,n
 return safe()

PQ=L/'combat-por-2/run01';PE=E/'combat-por-2';PD=R/'docs/combat-por-2'
src=PQ/'build/l2/source';GUARD=PQ/'build/guarded/simulation'
PARENT=dict(cap=192,challenge=2,dose=2,guard=True,identity=True,mode=2,pack=True,trace=False,variant=6)
def prev(tag,i,k,j=None):
 d=PQ/'runs'/tag;r=next(x for x in read(d/'rows'/f'{i}.gz') if x['arm']==k)
 c=read(resolve(r['artifact'],d))
 return c if j is None else c['entries'][j]
def left():return None
def check(res=0,secs=600):
 assert not paused() and (P1Q/'closed.json').is_file()
 return safe(res)
def progress(phase,**kw):
 put(Q/'progress.json',dict(kw,phase=phase,at=now(),left=left()),replace=True)
def note(stage,hypothesis,comparison,cost,caveat,next):
 with writer():
  event('research',stage=stage,hypothesis=hypothesis,comparison=comparison,cost=cost,caveat=caveat,next=next,host=health())
  progress(stage,next=next)
