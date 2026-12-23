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
X=R/'docs/outer-perf-1' if ARC else HERE
T=W/'OUTER-DATA-1'; A=Path(os.getenv('STS2_ASSET_ROOT',W/'sts2-assets')).resolve()
L=A/'experiment-logs';Q=L/'outer-perf-1/run01';Y=L/'outer-xl-1/run01'
HEAD='f22447e0bef921c16e62e218a7253fb064d75195'
START='2026-12-23T22:22:07+08:00'
ZIPHASH='ede8d6f16e0288330b310ba5336d3550fa15b1580a0d742b4e6d3ccd1891477b'
assert __debug__ and (ARC or HERE.name=='OUTER-PERF-1')
sys.dont_write_bytecode=True
sys.path.insert(0,str(F))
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
 return z['free']>110e9 and z['free']-reserve-6e9>100e9 and z['ram']>=3.9e9 and z['ac']==1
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
def run_path(tag):
 assert tag.isascii()and tag.replace('-','').isalnum()
 return Q/'arms'/tag
def check_cfg(c):
 assert set(c)=={'r','q','v','z','P','E','buffer','cycle','profile'}
 assert 1<=c['r']<=14 and 0<=c['P']<=8 and 0<=c['E']<=8 and c['P']+c['E']<=c['r']
 assert all(1<=c[k]<=3 for k in 'qvz') and c['buffer'] in (1,2) and 1<=c['cycle']<=16
 assert c['profile'] in ('light','heavy','minimal','shadow')
 return c
def cfg(r=10,P=0,E=0,q=2,v=2,z=2,buffer=1,cycle=16,profile='light'):
 return check_cfg(dict(locals()))
def mask(c,i):return 255 if i<c['P'] else 65280 if i<c['P']+c['E'] else 65535
def plans():
 a=read(X/'roster.gz');assert fh(X/'roster.gz')==read(Q/'identity.json')['roster']
 return {k:[d['seed']for d in v]for k,v in a['worlds'].items()}
def newplan(tag,panel,c,**more):
 a=run_path(tag)
 seeds=plans()[panel]
 assert not a.exists() and len(seeds)==len(set(seeds))>0 and not paused()
 z=dict(tag=tag,panel=panel,keys=seeds,config=check_cfg(c),digest=sig(c),sequence=sig(seeds),identity=fh(Q/'identity.json'),created=now(),**more)
 put(a/'start.json',z)
 put(a/'build.json',(U/'build.json').read_bytes())
 return z
