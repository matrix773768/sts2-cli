import os,sys,time,hashlib,json,csv,io,random,math,shutil,ctypes,datetime,subprocess,itertools,contextlib,msvcrt,gzip
from pathlib import Path
from collections import defaultdict,Counter
X=Path(__file__).resolve().parent;W=X.parent;G=W/'GRM-1';D=W/'GRM-3-DIAG-1';R=W/'sts2-rep'
AS=W/'sts2-assets/experiment-logs';OUT=AS/'grm-4/main';B=AS/'outer-bv-9/main'
SIM=W/'BV9-Entomancer/fix/simulation/crates'
os.chdir(X);assert X.name=='GRM-4'and __debug__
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
start={'first':1797852957.074}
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
 assert r['free']-5e9-14e9>100e9 and r['power']==1 and r['ram']>2e9 and r.get('temperature',0)<87,r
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
def audit():
 h=git('rev-parse','HEAD')
 assert h=='57e249f3f1478104fefb8e7b3aded6bf64bc4337'
 paths=[B/k for k in ['owner.json','status.json','request.json']]+[R/'AGENTS.md',R/'docs/CODEX_HANDOFF.md',R/'configs/rep-outer-official.json',G/'engine/38ae61e15dbf48.json.gz']
 paths += [R/'docs'/k/f for k in ['grm-3','grm-3-diag-1']for f in ['REPORT.md','REPRODUCE.md','METHOD.md'if k=='grm-3'else 'fields-map.json']]
 books=[]
 for d,b,tag in [(PARENT,ARCH,'e7e38d369189ecb495e8a0b044bfdebc6bf8b252dabe664a6b830fb77adb5eb9'),(P,A3,'3aa234e9469d859c6c16198cc59ad9cdd0be4d8c9e3f3fef27682ebc62c42334'),(D,AD,'eb839f8117dd9ee491400d10fbbe8c8f986ad7068c66dff9aea7815e78358309')]:
  assert fh(d/'MANIFEST.json')==tag==read(d/'SEAL.json')['manifest']
  m=read(d/'MANIFEST.json')
  for k,root in [('local',d),('external',b)]:
   for f,(n,h0)in m[k].items():assert (root/f).stat().st_size==n and fh(root/f)==h0,f
  paths.extend([d/'MANIFEST.json',d/'SEAL.json'])
  books.append([d.name,len(m['local']),len(m['external'])])
 for suffix in ['','-live']:
  meta=read(G/f'engine/38ae61e15dbf48{suffix}.json')
  for k,v in meta['lib'].items():assert fh(k)==v
  paths.append(Path(meta['args'][0]))
 for s in SEEDS:assert fh(ARCH/f'fit/{s}/P0.pt')==read(PARENT/'p0-lock.json')[str(s)+'P']
 assert fh(G/'engine/38ae61e15dbf48.json.gz')==read(P/'parent.json')['files'][str((G/'engine/38ae61e15dbf48.json.gz').relative_to(W))]
 return dict(head=h,status=git('status','--short'),protected={str(p.relative_to(W)):fh(p)for p in paths},proof=books)
if __name__=='__main__':
 assert not OUT.exists();OUT.mkdir(parents=True)
 with job('pin'):
  put('start.json',dict(**start,begin=datetime.datetime.fromtimestamp(start['first']).astimezone().isoformat(),zip='8bd45ad0c9ed299e126b5b7c38434173a0d31e3502dcbb667bf37ab3b51f667e',python=sys.version,inputs=[str(x)for x in (PARENT,P,D)],outputs=[str(X),str(OUT)],initial=guard(gpu=True)))
  p=audit();put('parent.json',p);print(p['proof'],guard(gpu=True))
