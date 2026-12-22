"""Isolated, single-threaded diagnostic workspace."""
from pathlib import Path
import ctypes,os,sys,subprocess,json,time,datetime,io,shutil,gzip,hashlib,csv,contextlib,msvcrt,platform
X=Path(__file__).resolve().parent;W=X.parent;R=W/'sts2-rep';S=R/'docs/grm-5'
E=W/'sts2-assets/experiment-logs';P=E/'grm-5/main';D=E/'grm-research-1/night01';SD=R/'docs/grm-5-diag-1';BV=E/'outer-bv-9/main'
assert X.name=='GRM-RESEARCH-1'and __debug__ and Path.cwd()==X
sys.dont_write_bytecode=True
(X/'tmp').mkdir(exist_ok=True)
for k in 'TMP TEMP TMPDIR TORCH_HOME XDG_CACHE_HOME TORCHINDUCTOR_CACHE_DIR'.split():os.environ[k]=str(X/'tmp')
os.environ.update(MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
import numpy as np
from collections import Counter,defaultdict
MAN='93316dbcda48bbc9f52422dc6536b39059667278bae34693e393d1e5969a6f50'
DIAG='a73e849411dfc5eaa81d177b7fc1174efcd6b90ef8087a2b234d6e5199023a51'
HEAD='d18426adf1fdbeba64b17974e1603b4af06ff894'
START=datetime.datetime.fromisoformat('2026-12-21T23:59:21.629114+08:00')
END=START+datetime.timedelta(seconds=36000)
def left():return END.timestamp()-time.time()
def now():return datetime.datetime.now().astimezone().isoformat(timespec='seconds')
def sha(b):return hashlib.sha256(b).hexdigest()
def fh(p):return sha(Path(p).read_bytes())
def js(f):return json.loads(Path(f).read_bytes())
def unpack(f):return json.loads(gzip.decompress(Path(f).read_bytes()))
def raw(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'),default=lambda v:v.item()).encode()
def put(p,data):
 p=Path(p).resolve();assert X in p.parents or D in p.parents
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
 with open('tables/'+k+'.csv',encoding='utf-8-sig')as f:return list(csv.DictReader(f))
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
 files=[S/'MANIFEST.json',S/'SEAL.json',R/'configs/rep-outer-official.json',R/'AGENTS.md',R/'docs/CODEX_HANDOFF.md']+[BV/p for p in ('owner.json','status.json','request.json')]
 assert fh(files[0])==js(files[1])['manifest']==MAN
 files.extend([SD/k for k in ('MANIFEST.json','SEAL.json','REPORT.md')])
 assert fh(SD/'MANIFEST.json')==js(SD/'SEAL.json')['manifest']==DIAG
 return dict(head=git('rev-parse','HEAD'),dirty=git('status','--short'),files={p.relative_to(W).as_posix():fh(p) for p in files})
def emit(item):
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

def state(phase,candidate,point,eta,closed=False):
 r=safety()
 v=dict(t0=START.isoformat(),deadline=END.isoformat(),asof=now(),elapsed_s=round(36000-left(),3),remaining_s=round(left(),3),phase=phase,candidate=candidate,resume=point,estimate_s=eta,closed=closed,health=r)
 f=X/'tmp'/('s%d'%os.getpid());f.write_bytes(raw(v))
 f.replace(X/'STATE.json')
 with open('progress.jsonl','ab')as g:g.write(raw(v)+b'\n')
def save_np(f,**kw):
 b=io.BytesIO();np.savez_compressed(b,**kw)
 return put(f,b.getvalue())
def get_np(f):
 with np.load(f,allow_pickle=False)as z:return dict(z)
if __name__=='__main__':
 with job('preflight'):
  import torch
  snap=protected()
  assert snap['head']==HEAD and git('rev-parse','HEAD^')=='2b2da61c0902f83154bf0908c451bab19f0922d4'
  assert git('diff','HEAD','--','configs/rep-outer-official.json','docs/grm-5','docs/grm-5-diag-1')==''
  assert fh(SD/'REPORT.md')==js(SD/'MANIFEST.json')['local']['REPORT.md'][1]
  x=dict(base=snap,machine=safety(),os=platform.platform(),logical=os.cpu_count(),torch=torch.__version__,numpy=np.__version__,python=sys.version,device=torch.cuda.get_device_name(0)if torch.cuda.is_available()else None,handoff={p.name:fh(p)for p in sorted(Path('handoff').iterdir())},zip='0ced670a8323e1fb6903dbc11ba09a368ed2433f0979bd0b58408b93ba03d4ee')
  print(put('base.json',x),x['machine'],x['device'],x['torch'],snap['dirty'])
  state('design',None,'pilot; no candidate trained or evaluated',1800)
