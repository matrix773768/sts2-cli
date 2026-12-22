"""Isolated local GRM-REUSE-2 workspace. Workers use one CPU thread each."""
from pathlib import Path
import ctypes,os,sys,subprocess,json,time,datetime,io,shutil,gzip,hashlib,csv,contextlib,msvcrt,platform,re,itertools,math,random
from functools import lru_cache
X=Path(__file__).resolve().parent;ARC=X.parent.name=='docs'
W=X.parents[2] if ARC else X.parent;R=W/'sts2-rep';E=W/'sts2-assets/experiment-logs';D=E/'grm-reuse-2/run01';BV=E/'outer-bv-9/main'
H=X/'handoff';P=R/'docs/grm-reuse-1';OLD=E/'grm-reuse-1/run01';TMP=W/'GRM-REUSE-2/tmp'
START=datetime.datetime.fromisoformat('2026-12-22T13:56:27.795798+08:00')
HEAD='031c6d8cd3b9937a9a2ae7ff44732641684a3c79'
assert __debug__ and (ARC or X.name=='GRM-REUSE-2'and Path.cwd()==X)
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

def protected():
 files=[R/'AGENTS.md',R/'docs/CODEX_HANDOFF.md',R/'configs/rep-outer-official.json',*[BV/f for f in ('owner.json','status.json','request.json')]]
 for tag in ('grm-reuse-1','grm-bind-1','grm-research-1','grm-5-diag-1','grm-5'):
  p=R/'docs'/tag
  files.extend(p/q for q in ('SEAL.json','MANIFEST.json','REPORT.md'))
  assert fh(p/'MANIFEST.json')==js(p/'SEAL.json')['manifest']
 assert fh(P/'MANIFEST.json')=='279d9b996c44d7fba803f3ef455b27cf80e6ea1b4b85a664946f08e401fb146a'
 files.extend(P/k for k in 'PROTOCOL.md STUDY.md METHOD.md CASES.md generate.py syntax.py student.py rank.py review.py kernel.c second_rank.py audit_answers.py freeze.json roster.json plan.json'.split())
 p=R/'docs/grm-bind-1'
 assert fh(p/'MANIFEST.json')=='6e6ff4ef029ba04c14560357963b141c20cf006fdd204a21e3fb9da005cf67e7'
 files.extend(p/q for q in ('METHOD.md','tables/training.csv','REPRODUCE.md'))
 return dict(head=git('rev-parse','HEAD'),dirty=git('status','--short'),branch=git('branch','--show-current'),files={p.relative_to(W).as_posix():fh(p)for p in files})
def emit(item):
 with open(X/'tmp/io.lock','a+b')as q:
  q.seek(0);msvcrt.locking(q.fileno(),msvcrt.LK_LOCK,1)
  with open('events.jsonl','ab')as f:f.write(raw(item)+b'\n')
@contextlib.contextmanager
def job(tag):
 assert not Path('SEAL.json').exists()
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
 assert not (X/'PAUSE').exists()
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
SEEDS=(9461,15991,38327,78691,99233,120011,145007)
K=(8,32,128)
LAYERS='IMVU'
ARMS='BHRDE'
FULL=tuple('BHR')+tuple(m+str(j)for j in range(7)for m in 'DE')
def path(k,c):return D/k/(c+'.npz')
def names(label):return js(X/'roster.json')['ids'][label]
def state():
 import sklearn,scipy,winreg
 with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,'HARDWARE\\DESCRIPTION\\System\\CentralProcessor\\0')as key:cpu=winreg.QueryValueEx(key,'ProcessorNameString')[0]
 a=protected();assert a['head']==HEAD
 assert not D.exists();D.mkdir(parents=True)
 for k in ('check','score','offline'):
  p=Path(k+'.txt')
  put(k+'-out.txt',p.read_bytes().replace(b'\\r',b''))
 assert 'Ran 12 tests'in Path('check-out.txt').read_text()
 assert fh(OLD/'private/seed.gz')==js(P/'roster.json')['private']
 z=dict(started=START.isoformat(),at=now(),protection=a,host=platform.platform(),cpu=cpu,logical=os.cpu_count(),threads=1,gpu='RTX 4050 Laptop GPU 6141 MiB, unused',python=sys.version,numpy=np.__version__,scipy=scipy.__version__,sklearn=sklearn.__version__,health=safety(),package=fh(Path.home()/'Downloads/GRM-REUSE-2-handoff.zip'),files={v.relative_to(X).as_posix():fh(v) for v in H.rglob('*') if v.is_file()})
 assert z['package']=='877544d10f8f674e5d211d339d44e6fc9c609e2dcf057466466767d1e177c0ac'
 put('baseline.json',z)
 print(now(),z['cpu'],z['health'],z['sklearn'])
if __name__=='__main__':
 with job('preflight'):state()
