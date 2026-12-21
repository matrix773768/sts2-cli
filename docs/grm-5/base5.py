import os,sys,time,hashlib,json,csv,io,random,math,shutil,ctypes,datetime,subprocess,itertools,contextlib,msvcrt,gzip
from pathlib import Path
from collections import defaultdict,Counter
X=Path(__file__).resolve().parent;W=X.parent;G=W/'GRM-1';D=W/'GRM-3-DIAG-1';R=W/'sts2-rep'
AS=W/'sts2-assets/experiment-logs';OUT=AS/'grm-5/main';B=AS/'outer-bv-9/main'
SIM=W/'BV9-Entomancer/fix/simulation/crates'
os.chdir(X);assert X.name=='GRM-5'and __debug__
for k in 'TEMP TMP TMPDIR CUDA_CACHE_PATH TORCH_HOME XDG_CACHE_HOME TORCHINDUCTOR_CACHE_DIR TORCH_EXTENSIONS_DIR TRITON_CACHE_DIR CARGO_HOME'.split():
 p=X/'tmp'/k;p.mkdir(parents=True,exist_ok=True);os.environ[k]=str(p)
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1',CUBLAS_WORKSPACE_CONFIG=':4096:8')
try:import orjson
except ImportError:
 sys.path.append(str(Path(sys.base_prefix)/'Lib/site-packages'));import orjson
import numpy as np
PARENT=W/'GRM-2';ARCH=AS/'grm-2/main';P=W/'GRM-3';A3=AS/'grm-3/main';AD=AS/'grm-3-diag-1/main'
SEEDS=[7739,21833,39079,50147,62819,73237,91331]
DIMS=[16,32,64,128,256];NS=[0,1,4,16,64,256,1024];KS=[4,16,64]
def enc(z):return orjson.dumps(z,option=orjson.OPT_NON_STR_KEYS|orjson.OPT_SORT_KEYS|orjson.OPT_SERIALIZE_NUMPY)
def sha(b):return hashlib.sha256(b).hexdigest()
def sig(z):return sha(enc(z))
def fh(f):
 d=hashlib.sha256()
 with Path(f).open('rb')as fp:
  for b in iter(lambda:fp.read(1<<20),b''):d.update(b)
 return d.hexdigest()
def read(f):
 f=Path(f);b=f.read_bytes()
 return orjson.loads(gzip.decompress(b)if f.suffix=='.gz'else b)
def put(f,x):
 f=(X/f).resolve();assert X in f.parents or OUT in f.parents
 b=x if isinstance(x,bytes)else x.encode('utf8')if isinstance(x,str)else enc(x)
 if f.suffix=='.gz':b=gzip.compress(b,compresslevel=3,mtime=0)
 f.parent.mkdir(parents=True,exist_ok=True)
 if f.exists():assert f.read_bytes()==b,f
 else:
  p=f.with_suffix(f'.{os.getpid()}.part')
  with p.open('xb')as fp:fp.write(b);fp.flush();os.fsync(fp.fileno())
  p.rename(f)
 return sha(b)
def tab(k,rs):
 rs=list(rs);assert rs,k
 b=io.StringIO(newline='');w=csv.DictWriter(b,list(dict.fromkeys(j for r in rs for j in r)),lineterminator='\n')
 w.writeheader();w.writerows(rs);return put('tables/'+k+'.csv','\ufeff'+b.getvalue())
def loadtab(k):
 with open('tables/'+k+'.csv',encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def savearr(p,**kw):
 b=io.BytesIO();np.savez_compressed(b,**kw);return put(p,b.getvalue())
def now():return datetime.datetime.now().astimezone().isoformat(timespec='seconds')
start={'first':1797859172.56}
def health(gpu=False):
 s=(ctypes.c_ubyte*12)();assert ctypes.windll.kernel32.GetSystemPowerStatus(s)
 a=(ctypes.c_ulonglong*8)();a[0]=64;assert ctypes.windll.kernel32.GlobalMemoryStatusEx(a)
 r=dict(at=now(),elapsed=round(time.time()-start['first'],1),power=int(s[0]),ram=a[2],free=shutil.disk_usage(OUT).free,pid=os.getpid())
 if gpu:
  raw=subprocess.check_output(['nvidia-smi','--query-gpu=name,temperature.gpu,memory.free,utilization.gpu','--format=csv,noheader,nounits'],text=True,creationflags=0x8000000).strip().split(', ')
  r.update(name=raw[0],temperature=int(raw[1]),available=int(raw[2]),busy=int(raw[3]))
 return r
def guard(reserve=2600,gpu=False):
 r=health(gpu)
 assert r['free']-5e9-24e9>100e9 and r['power']==1 and r['ram']>2e9 and r.get('temperature',0)<87,r
 assert not read(B/'owner.json') and read(B/'status.json')['state']=='error'
 return r
def log(**kw):
 with (X/'runs.jsonl').open('ab')as f:f.write(enc(dict(at=now(),**kw))+b'\n')
@contextlib.contextmanager
def job(name,reserve=2600):
 assert not Path('SEAL.json').exists()
 with (X/'tmp'/(name+'.lck')).open('a+b')as f:
  f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
  t=time.perf_counter();c=time.process_time();log(job=name,start=guard(reserve,True))
  why=None
  try:yield
  except BaseException as ex:why=repr(ex)[:700];raise
  finally:log(job=name,wall=time.perf_counter()-t,cpu=time.process_time()-c,issue=why,end=health())
def git(*a):return subprocess.check_output(['git','--no-optional-locks','-C',R,*a],creationflags=0x8000000).decode().strip()

F=W/'GRM-4';O4=AS/'grm-4/main';V=R/'docs/grm-4';T=OUT/'sealed';A=OUT/'answers'
IDS=[51023,61027,71039,81041,91043,101051,111053]
ARMS=['DV','DH','CV','CH','NV','NH'];BUD=[0,2,4,8,16,32,64]
PARENT_HASH='cc752b675009798351e8b5e650c22b56a9031f5134ca8d22b59a26101094b46d'
FROZEN='d233e5e68bd1f3a60e74820274d4e7c134fe125563ec363646da16a7c51467a8'
def audit():
 assert fh(F/'MANIFEST.json')==PARENT_HASH==read(F/'SEAL.json')['manifest']
 book=read(F/'MANIFEST.json')
 for label,d in [('local',F),('external',O4)]:
  for f,(n,h)in book[label].items():
   assert (d/f).stat().st_size==n and fh(d/f)==h
   if d==F and f!='start.json':assert fh(V/f)==h
 assert fh(O4/'train/ckpt12288.pt')==FROZEN==read(F/'train-freeze.json')['ckpt']
 assert fh(O4/'train/cache.npz')==read(F/'prediction-lock.json')['cache']
 files=[B/k for k in ['owner.json','status.json','request.json']]+[R/'AGENTS.md',R/'docs/CODEX_HANDOFF.md',R/'configs/rep-outer-official.json',F/'MANIFEST.json',F/'SEAL.json',G/'engine/38ae61e15dbf48.json.gz']
 assert fh(files[-1])==read(F/'parent.json')['protected'][str(files[-1].relative_to(W))]
 return dict(head=git('rev-parse','HEAD'),dirty=git('status','--short'),base=git('diff','--stat','7d2ab61d','HEAD'),old={str(p.relative_to(W)):fh(p)for p in files},parent=FROZEN,n=[len(book[k])for k in ('local','external')])
def state(tag,level=-1,updates=0,n=0,rate=0,eta=None,resume='',issue='',**kw):
 r=dict(phase=tag,course=level,updates=updates,samples=n,rate=rate,remaining_s=eta,health=guard(gpu=True),issue=issue,resume=resume,**kw)
 path=X/'state'/f'{time.time_ns()}_{tag}.json';put(path,r)
 return r
def check_input():
 logs=[]
 for args in (['verify.py'],['kit/test_contract.py'],['kit/check_pairs.py','kit/fixture.json','kit/fixture.jsonl']):
  r=subprocess.run([sys.executable,'-B','-X','utf8',*args],capture_output=True,check=True)
  logs.append((r.stdout+r.stderr).decode().replace('\r',''))
 put('kit-log.txt','\n'.join(logs))
if __name__=='__main__':
 assert not OUT.exists();OUT.mkdir(parents=True)
 with job('initial'):
  check_input()
  put('L6-boundary.json',dict(challenge_only=['defense-constrained kill probability change','compare energy vs strength probability response','compare two additions by expected strength derivative'],allow_training=False,engineering='unrelated binomial subsets only',locked=now()))
  p=audit();put('parent.json',p)
  print(p['head'],p['dirty'],p['n'])
  print(state('initial',start=start['first'],zip='127a970e9e8ace80bbe423dec572bf756383d40424eb8e8ea69b811543db9803',workers=0,py=sys.version,numpy=np.__version__,json=orjson.__version__,drive='C'))
