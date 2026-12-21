"""Isolated, single-threaded diagnostic workspace."""
from pathlib import Path
import ctypes,os,sys,subprocess,json,time,datetime,io,shutil,gzip,hashlib,csv,contextlib,msvcrt,platform
X=Path(__file__).resolve().parent;W=X.parent;R=W/'sts2-rep';S=R/'docs/grm-5'
E=W/'sts2-assets/experiment-logs';P=E/'grm-5/main';D=E/'grm-5-diag-1/run01';BV=E/'outer-bv-9/main'
assert X.name=='GRM-5-DIAG-1'and __debug__ and Path.cwd()==X
sys.dont_write_bytecode=True
(X/'tmp').mkdir(exist_ok=True)
for k in 'TMP TEMP TMPDIR TORCH_HOME XDG_CACHE_HOME TORCHINDUCTOR_CACHE_DIR'.split():os.environ[k]=str(X/'tmp')
os.environ.update(MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
from probe import *
from collections import defaultdict
ARMS=['DV','DH','CV','CH'];GS=[5,6,7,8,18];RED=['max','min','sum'];CATS=['number','ACT','RESPOND','mixed']
START=datetime.datetime.fromisoformat('2026-12-21T23:10:16.565769+08:00')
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
 return dict(head=git('rev-parse','HEAD'),dirty=git('status','--short'),files={p.relative_to(W).as_posix():fh(p)for p in files})
assert fh(S/'MANIFEST.json')==js(S/'SEAL.json')['manifest']==MAN
origin=verify(S)
def source(name,ext=False):
 assert 'l6' not in name.lower() and 'challenge' not in name.lower() and 'private'not in name.lower()
 return origin(name,ext)
def parent(name):return source(name,P)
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
def inputs():
 z=js('inputs.json')
 assert z['base']==protected()
 for name,h in z['external'].items():assert fh(parent(name))==h
 for name,h in z['source'].items():assert fh(source(name))==h
def check():
 assert fh('plan.json')==Path('plan.sha256').read_text().split()[0]
 assert all(fh(k)==v for k,v in js('plan.json')['code'].items())
 assert js('inputs.json')['base']==protected()
def controller():
 p=machine(source,P);p.math=__import__('math');p.torch.set_num_threads(1);p.torch.set_grad_enabled(False)
 assert p.torch.get_num_threads()==1
 return p
def loadnet(p,a,s):
 n=p.load(a,parent('train/'+a+'/'+s+'.pt'))
 assert list(n.seeds)==SEEDS and not n.training and not any(x.requires_grad for x in n.parameters())
 return n
def frozen(k):
 f=D/(k+'.json.gz');assert fh(f)==js('inputs.json')['panels'][k]
 return unpack(f)
def stem(a,i,k):return a+'_'+STAGES[i].replace('/','_')+'_'+k
def npfile(a,i,k):return D/(stem(a,i,k)+'.npz')
def arr(a,i,k):
 f=npfile(a,i,k)
 assert fh(f)==js(f.with_suffix('.check'))['sha']
 with np.load(f,allow_pickle=False)as v:return dict(v)
def archive(a,i,k,z,elapsed):
 f=npfile(a,i,k)
 if not f.exists():
  b=io.BytesIO();np.savez_compressed(b,**z);put(f,b.getvalue())
 with np.load(f,allow_pickle=False)as y:assert set(y)==set(z)and all(np.array_equal(y[j],z[j])for j in y)
 put(f.with_suffix('.check'),dict(key=f.stem,sha=fh(f),plan=fh('plan.json'),elapsed=elapsed,health=safety()))
def oldcheck(a,s,z,complete=False):
 l,u=s.split('/u')
 with np.load(parent(f'test/{a}/curve/{l[1:]}_{int(u)}_primary_64.npz'))as w:
  for k in ['status','answer']:assert np.array_equal(w[k],z[k][:,:128]),(a,s,k)
  assert np.array_equal(w['cost'][:,:,0],z['paid'][:,:128])
 if s==STAGES[-1] and complete:
  with np.load(parent(f'test/{a}/main/b64.npz'))as w:
   for k in ['status','answer']:assert np.array_equal(w[k],z[k]),(a,s,k)
   assert np.array_equal(w['cost'][:,:,0],z['paid'])
   n=w['ops'].shape[-1];assert np.array_equal(w['ops'],z['ops'][:,:,:n]) and (z['ops'][:,:,n:]==-1).all()
