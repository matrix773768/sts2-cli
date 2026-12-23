"""GRM-RESEARCH-2 local workspace. No write access required to a parent experiment."""
import os,sys,time,datetime,subprocess,json,ctypes,shutil,msvcrt,hashlib,io,csv,gzip,math,traceback,random,secrets,contextlib,itertools,gc
from pathlib import Path
from collections import Counter,defaultdict
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor,as_completed
HERE=Path(__file__).resolve().parent;ARC=HERE.parent.name=='experiments'
W=HERE.parents[2] if ARC else HERE.parent
R=W/'sts2-rep';X=R/'docs/grm-research-2'if ARC else HERE
EXP=R/'experiments';A=W/'sts2-assets';ROOT=A/'experiment-logs';U=ROOT/'grm-research-2/run01';H=X/'handoff';V=ROOT/'outer-bv-8/main';B=ROOT/'outer-bv-9/main'
TEMP=W/'GRM-RESEARCH-2/tmp';HEAD='c3cb774bdd769ab6d383f40282e5f200d17bba9d'
assert __debug__ and (ARC or HERE.name=='GRM-RESEARCH-2'and HERE==Path.cwd())
for k in ['TEMP','TMP','TMPDIR','CUDA_CACHE_PATH','TORCH_HOME','XDG_CACHE_HOME','TRITON_CACHE_DIR']:os.environ[k]=str(TEMP)
for k in ['MKL_NUM_THREADS','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS','BLIS_NUM_THREADS']:os.environ[k]='1'
os.environ['CUBLAS_WORKSPACE_CONFIG']=':4096:8';sys.dont_write_bytecode=True
import numpy as np
try:import orjson
except ImportError:
 sys.path.append(str(Path(sys.base_prefix)/'Lib/site-packages'));import orjson
for d in [R/'engine',EXP/'outer-deploy-1',EXP/'outer-route-1',EXP/'bv-diag-1',EXP/'outer-bv-8',EXP/'outer-bv-9']:sys.path.append(str(d))
def raw(z):return orjson.dumps(z,option=orjson.OPT_SERIALIZE_NUMPY|orjson.OPT_NON_STR_KEYS|orjson.OPT_SORT_KEYS,default=lambda v:str(v)if isinstance(v,Path)else v.tolist())
def sha(b):return hashlib.sha256(b).hexdigest()
def sig(z):return sha(raw(z))
def fh(p):return sha(Path(p).read_bytes())
def read(p):
 p=Path(p);b=p.read_bytes()
 return orjson.loads(gzip.decompress(b)if p.suffix=='.gz'else b)
def put(p,z,level=2):
 assert not ARC and not (X/'SEAL.json').exists()
 p=Path(str(Path(p).resolve()).removeprefix(chr(92)*2+'?'+chr(92)));assert X in p.parents or U in p.parents,p
 p.parent.mkdir(parents=True,exist_ok=True)
 b=z if isinstance(z,bytes)else z.encode()if isinstance(z,str)else raw(z)
 if p.suffix=='.gz':b=gzip.compress(b,compresslevel=level,mtime=0)
 if p.exists():assert p.read_bytes()==b,p
 else:
  q=p.with_name(p.name+'.'+str(time.time_ns())+'.partial')
  with q.open('xb')as o:o.write(b);o.flush();os.fsync(o.fileno())
  q.rename(p)
 return sha(b)
def tab(k,rows):
 rows=list(rows);assert rows
 p=io.StringIO(newline='');w=csv.DictWriter(p,list(dict.fromkeys(x for r in rows for x in r)),lineterminator='\n')
 w.writeheader();w.writerows(rows);return put(X/'tables'/(k+'.csv'),'\ufeff'+p.getvalue())
def readtab(k):
 with open(X/'tables'/(k+'.csv'),encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def git(*args):return subprocess.check_output(['git','--no-optional-locks','-C',R,*args]).decode().strip()
def now():return datetime.datetime.now().astimezone().isoformat(timespec='seconds')
CLOCK=read(X/'clock.json')
def elapsed():return time.time()-datetime.datetime.fromisoformat(CLOCK['t0']).timestamp()
def rng(*x):return np.random.default_rng(int(sig(['nr2',*x])[:15],16))
def seed(*x):return int(sig(['nr2',*x])[:15],16)
def left():return datetime.datetime.fromisoformat(CLOCK['end']).timestamp()-time.time()
def health():
 p=(ctypes.c_ubyte*12)();assert ctypes.windll.kernel32.GetSystemPowerStatus(p)
 a=(ctypes.c_ulonglong*8)();a[0]=64;assert ctypes.windll.kernel32.GlobalMemoryStatusEx(a)
 t=(ctypes.c_ulonglong*12)();t[0]=80;assert ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),t,80)
 return dict(at=now(),ac=p[0],ram=a[2],peak=t[1],free=shutil.disk_usage(W).free,pid=os.getpid())
def guard():
 assert left()>0
 h=health();assert h['ac']==1 and h['free']>110e9 and h['ram']>3900e6,h
 assert not (U/'STOP').exists() and not (U/'closed.json').exists()
 assert not read(B/'owner.json')and read(B/'status.json')['state']=='error'
 return h
def rel(p):return Path(p).relative_to(U).as_posix()
def bind(p):return dict(path=rel(p),hash=fh(p),size=p.stat().st_size)
def unbind(r):
 f=U/r['path'];assert f.resolve()==f and U in f.parents and fh(f)==r['hash'];return read(f)
def tag(k,z):
 a=k+'.json';put(X/(k+'.sha256'),put(X/a,z)+'  '+a+'\n')
def lock(k):
 a=X/(k+'.json');assert fh(a)==(X/(k+'.sha256')).read_text().split()[0]
 z=read(a)
 for f,h in z.get('files',{}).items():
  assert fh((HERE if f.endswith('.py')else X)/f)==h,f
 return z
def files(names):return {k:fh(HERE/k)for k in names.split()}
def emit(file,row):
 assert not ARC and not (X/'SEAL.json').exists()
 with open(TEMP/'io.lock','a+b')as f:
  f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_LOCK,1)
  with (X/(file+'.jsonl')).open('ab')as out:out.write(raw(row)+b'\n')
def log(k):return [orjson.loads(x)for x in (X/(k+'.jsonl')).read_bytes().splitlines()]
@contextlib.contextmanager
def job(name=None):
 name=name or '-'.join([Path(sys.argv[0]).stem,*sys.argv[1:]])
 with open(TEMP/(name+'.lock'),'a+b')as f:
  f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
  t=time.monotonic();a=time.process_time();err='';h=guard()
  emit('jobs',dict(job=name,start=h,argv=sys.argv))
  try:yield
  except BaseException as e:
   err=repr(e)[:360];put(U/'incidents'/f'{name}-{time.time_ns()}.json',dict(trace=traceback.format_exc(),start=h));raise
  finally:emit('jobs',dict(job=name,end=health(),seconds=time.monotonic()-t,cpu=time.process_time()-a,error=err))
def update(task,i,n,t,**kw):
 h=guard();a=time.monotonic()-t;eta=round((n-i)*a/max(1,i),1)
 emit('progress',dict(task=task,i=i,n=n,seconds=a,eta=eta,status=h,**kw))
 print(now(),task,i,n,round(a,2),eta,flush=True)
def snap():
 a=[R/'AGENTS.md',R/'docs/CODEX_HANDOFF.md',R/'configs/rep-outer-official.json',R/'configs/rep-battle-official.json',V/'closed.json',V/'inventory.json.gz',V/'build.json',B/'native/order-v2/accepted.json',B/'native/order-v2/identity.json',*[B/x for x in ('owner.json','status.json','request.json')]]
 for k in ['outer-bv-8','bv-diag-1','outer-route-p2']:a.append(EXP/k/'results/closed.json')
 for k in ('actor','collector','value'):a.append(A/read(R/'configs/rep-outer-official.json')[k]['path'])
 a.extend([P/'closed.json',D/'closed.json',PD/'closed.json',DD/'closed.json'])
 for k in ('grm-reuse-2','grm-reuse-3','grm-bridge-1','grm-bridge-diag-1'):
  d=R/'docs'/k;a.extend([d/'SEAL.json',d/'MANIFEST.json']);assert fh(d/'MANIFEST.json')==read(d/'SEAL.json')['manifest']
 return dict(head=git('rev-parse','HEAD'),branch=git('branch','--show-current'),dirty=git('status','--short'),pins={p.relative_to(W).as_posix():fh(p)for p in a})
@lru_cache(None)
def registry():
 v=lock('streams');return unbind(v['pool'])
def pair(k,i):
 if k.startswith('final'):lock('confirm')
 return registry()['keys'][k][i][:2]
def ids(k):
 if k.startswith('final'):lock('confirm')
 return [z['seed']for z in registry()['worlds'][k]]
ARMS=['L','X','Phi','M']
SEEDS=[2113,6539,12073,17489,35023]
E=EXP/'grm-bridge-1';P=ROOT/'grm-bridge-1/run01';D=R/'docs/grm-bridge-1'
sys.path.insert(0,str(E))
import brbase as old
assert old.ARC and old.X==D and old.U==P
for k in ['TEMP','TMP','TMPDIR','CUDA_CACHE_PATH','TORCH_HOME','XDG_CACHE_HOME','TRITON_CACHE_DIR']:os.environ[k]=str(TEMP)
old.TEMP=TEMP
PD=ROOT/'grm-bridge-diag-1/run01';DD=R/'docs/grm-bridge-diag-1'
def npz(p,**zs):
 buf=io.BytesIO();np.savez_compressed(buf,**zs);put(p,buf.getvalue())
def unpack(p):
 with np.load(p,allow_pickle=False)as z:return dict(z)
