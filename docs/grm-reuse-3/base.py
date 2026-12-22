"""Isolated local GRM-REUSE-3 workspace. Workers use one CPU thread each."""
from pathlib import Path
import ctypes,os,sys,subprocess,json,time,datetime,io,shutil,gzip,hashlib,csv,contextlib,msvcrt,platform,re,itertools,math,random
from functools import lru_cache
X=Path(__file__).resolve().parent;ARC=X.parent.name=='docs'
W=X.parents[2] if ARC else X.parent;R=W/'sts2-rep';E=W/'sts2-assets/experiment-logs';D=E/'grm-reuse-3/run01';BV=E/'outer-bv-9/main'
H=X/'handoff';P=R/'docs/grm-reuse-2';OLD=E/'grm-reuse-2/run01';TMP=W/'GRM-REUSE-3/tmp'
HEAD='e791b68af1a12824f1777f85065669292cf2f1e2'
assert __debug__ and (ARC or X.name=='GRM-REUSE-3'and Path.cwd()==X)
for k in ('TEMP','TMP','TMPDIR','CUDA_CACHE_PATH','TORCH_HOME','TORCHINDUCTOR_CACHE_DIR','TRITON_CACHE_DIR','XDG_CACHE_HOME','TORCH_EXTENSIONS_DIR'):os.environ[k]=str(TMP)
os.environ['CUBLAS_WORKSPACE_CONFIG']=':4096:8'
sys.dont_write_bytecode=True
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
import numpy as np
from collections import Counter, defaultdict
def now():return datetime.datetime.now().astimezone().isoformat(timespec='seconds')
def sha(b):return hashlib.sha256(b).hexdigest()
def fh(p):return sha(Path(p).read_bytes())
def js(f):return json.loads(Path(f).read_bytes())
def unpack(f):return json.loads(gzip.decompress(Path(f).read_bytes()))
def raw(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'),default=lambda v:v.item()).encode()
def put(p,data):
 assert not ARC and not (X/'SEAL.json').exists();p=Path(p).resolve();assert X in p.parents or D in p.parents
 p.parent.mkdir(parents=True,exist_ok=True)
 b=data if isinstance(data,bytes)else data.encode()if isinstance(data,str)else raw(data)
 if p.suffix=='.gz':b=gzip.compress(b,compresslevel=3,mtime=0)
 if p.exists():assert p.read_bytes()==b,p
 else:
  f=p.with_suffix('.%s.partial'%os.getpid())
  with f.open('xb')as o:o.write(b);o.flush();os.fsync(o.fileno())
  f.rename(p)
 return sha(b)
def table(k,z):
 z=list(z);assert z
 b=io.StringIO(newline='');o=csv.DictWriter(b,list(dict.fromkeys(j for row in z for j in row)),lineterminator='\n')
 o.writeheader();o.writerows(z);return put('tables/'+k+'.csv','\ufeff'+b.getvalue())
def readtab(k):
 with open(X/('tables/'+k+'.csv'),encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def git(*a):return subprocess.check_output(['git','--no-optional-locks','-C',R,*a]).decode().strip()
def safety():
 s=(ctypes.c_ubyte*12)();assert ctypes.windll.kernel32.GetSystemPowerStatus(s)
 a=(ctypes.c_ulonglong*8)();a[0]=64;assert ctypes.windll.kernel32.GlobalMemoryStatusEx(a)
 t=(ctypes.c_ulonglong*12)();t[0]=80;assert ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),t,80)
 r=dict(at=now(),disk=shutil.disk_usage(W).free,ac=int(s[0]),ram=int(a[2]),peak=int(t[1]),pid=os.getpid())
 assert r['disk']>112e9 and r['ac']==1 and r['ram']>2e9,r
 assert not js(BV/'owner.json') and js(BV/'status.json')['state']=='error'
 return r

CLOCK=js(X/'clock.json')
START=datetime.datetime.fromisoformat(CLOCK['t0'])
def elapsed():return max(time.time()-START.timestamp(),time.monotonic()-CLOCK['mono'] if abs(time.time()-time.monotonic()-CLOCK['boot'])<30 else 0)
def remaining():return 7200-elapsed()
def protect():
 files=[R/'AGENTS.md',R/'docs/CODEX_HANDOFF.md',R/'configs/rep-outer-official.json',*[BV/f for f in ('owner.json','status.json','request.json')]]
 for tag in ('grm-reuse-1','grm-reuse-2','grm-bind-1','grm-research-1','grm-5'):
  p=R/'docs'/tag
  files.extend(p/q for q in ('SEAL.json','MANIFEST.json','REPORT.md'))
  assert fh(p/'MANIFEST.json')==js(p/'SEAL.json')['manifest']
 assert fh(P/'MANIFEST.json')=='b2dafd39a2d18b377ca6c8fa965c7e71ed95890b5ac148ea25a368af8a040993'
 files.extend(P/k for k in 'METHOD.md syntax.py teach.py search.py engine.c solve.py make.py common.py reference.py plan.json freeze.json'.split())
 files.extend(OLD/('trees/train/E%d.npz'%j)for j in range(3))
 files.extend([OLD/'native/engine.dll',E/'grm-reuse-1/run01/native/search.dll'])
 return dict(head=git('rev-parse','HEAD'),dirty=git('status','--short'),branch=git('branch','--show-current'),files={p.relative_to(W).as_posix():fh(p)for p in files})
protected=protect
def emit(item):
 with open(X/'tmp/io.lock','a+b')as q:
  q.seek(0);msvcrt.locking(q.fileno(),msvcrt.LK_LOCK,1)
  with open('events.jsonl','ab')as f:f.write(raw(item)+b'\n')
@contextlib.contextmanager
def job(tag):
 assert not ARC and not Path('SEAL.json').exists() and remaining()>490,(tag,remaining())
 with open(X/'tmp'/(tag+'.lock'),'a+b')as f:
  f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
  t=time.perf_counter();cpu=time.process_time();why=''
  emit(dict(job=tag,start=safety()))
  try:yield
  except BaseException as e:why=repr(e)[:220];raise
  finally:emit(dict(job=tag,end=safety(),issue=why,cpu=time.process_time()-cpu,seconds=time.perf_counter()-t))


def codecheck(name):
 a=js(X/(name+'.json'));assert fh(X/(name+'.json'))==(X/(name+'.sha256')).read_text().split()[0]
 for k,h in a['files'].items():assert fh(X/k)==h,k
 return a
def signed(name,d):
 put(name+'.sha256',put(name+'.json',d)+'  '+name+'.json\n')
def save_np(f,**kw):
 b=io.BytesIO();np.savez_compressed(b,**kw)
 return put(f,b.getvalue())
def get_np(f):
 with np.load(f,allow_pickle=False) as z:return dict(z)
def filegroup(names):return {n:fh(X/n) for n in names.split()}

def progress(tag,done,n,t,step=''):
 status=safety();dt=time.monotonic()-t
 v=dict(tag=tag,count=done,n=n,seconds=round(dt,4),rate=round(done/max(1e-8,dt),4),remaining=round((n-done)*dt/done,2),resume=step,health=status)
 with open(X/'tmp/io.lock','a+b')as q:
  q.seek(0);msvcrt.locking(q.fileno(),msvcrt.LK_LOCK,1)
  with open('progress.jsonl','ab')as f:f.write(raw(v)+b'\n')
 print(now(),tag,done,n,round(dt,2),v['remaining'],flush=True)
 assert not (X/'PAUSE').exists() and remaining()>480
def block(p):
 p=Path(p);m=p.with_suffix(p.suffix+'.ok')
 if not m.exists():return None
 a=js(m);assert fh(p)==a['hash'],p
 return a
def save(p,arrays,**meta):
 z=block(p)
 if z:assert all(z[k]==v for k,v in meta.items()if k not in ('seconds',));return z
 if p.exists():
  a=get_np(p);assert a.keys()==arrays.keys() and all(np.array_equal(a[k],b)for k,b in arrays.items())
 else:save_np(p,**arrays)
 z=dict(hash=fh(p),**meta)
 put(p.with_suffix(p.suffix+'.ok'),z)
 return z
def load(p):
 assert block(p);return get_np(p)
SEEDS=(9461,15991,38327)
K=(8,32,128)
PREFIX=(1,2,4,8,16,24,32,64,128)
LAYERS='IMVU'
ARMS='EDFG'
TIERS={'T':(4096,4,8,1,128),'S':(16384,8,16,2,256),'M':(65536,16,24,3,512),'L':(131072,32,32,3,1024),'L+':(262144,48,48,3,2048)}
def path(k,c):return D/k/(str(c)+'.npz')
def seed(*k):return int(sha(raw(('reuse3',)+k))[:15],16)
def rng(*k):return np.random.default_rng(seed(*k))
def roster(tag):return js(X/'streams.json')['env'][tag]
def names(tag):
 a=roster(tag)
 if tag=='main':a=a[:codecheck('plan')['ne']]
 return a
def parent():
 if str(P)not in sys.path:sys.path.append(str(P))
 import common
 assert common.X==P and common.D==OLD
 common.TMP=D/'native'
 return common
def touch(k,**info):
 emit0={'at':now(),'tag':k,'spent':round(elapsed(),3),'left':round(remaining(),3),'health':safety(),**info}
 with open(TMP/'io.lock','a+b')as q:
  q.seek(0);msvcrt.locking(q.fileno(),msvcrt.LK_LOCK,1)
  with open(X/'measure.jsonl','ab')as f:f.write(raw(emit0)+b'\n')
 print(now(),k,round(remaining()/60,2),str(info)[:135],flush=True)
def log(j):return list(map(json.loads,(X/(j+'.jsonl')).read_bytes().splitlines()))
