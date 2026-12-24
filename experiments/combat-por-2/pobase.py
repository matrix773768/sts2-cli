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
X=R/'docs/combat-por-2' if ARC else HERE
T=W/'OUTER-DATA-1'; A=Path(os.getenv('STS2_ASSET_ROOT',W/'sts2-assets')).resolve()
L=A/'experiment-logs';Q=L/'combat-por-2/run01';Y=L/'outer-xl-1/run01'
HEAD='7198eac69289f4825ff58cc9900f1e78d18eb89d'
START='2026-12-24T12:54:06+08:00'
ZIPHASH='528e2051ad5868784f0ad4cdfb9c41ab4bf054fff6e2a684f0c6c804b989073e'
Z=L/'outer-perf-1/run01';ZE=E/'outer-perf-1';ZD=R/'docs/outer-perf-1'
assert __debug__ and (ARC or HERE.name=='COMBAT-POR-2')
sys.dont_write_bytecode=True
P1P=E/'combat-por-1-night';P1D=R/'docs/combat-por-1-night';P1Q=L/'combat-por-1-night/run01'
sys.path[1:1]=[str(P1P),str(F)]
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
 return z['free']>75e9 and z['free']-reserve-4e9>70e9 and z['ram']>=3.9e9 and z['ac']==1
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

src=P1Q/'build/p10/source'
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
