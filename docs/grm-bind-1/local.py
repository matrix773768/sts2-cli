"""Isolated, single-threaded diagnostic workspace."""
from pathlib import Path
import ctypes,os,sys,subprocess,json,time,datetime,io,shutil,gzip,hashlib,csv,contextlib,msvcrt,platform
X=Path(__file__).resolve().parent;ARCHIVE=X.parent.name=='docs';W=X.parents[2] if ARCHIVE else X.parent;R=X.parents[1] if ARCHIVE else W/'sts2-rep';S=R/'docs/grm-5'
E=W/'sts2-assets/experiment-logs';P=E/'grm-5/main';D=E/'grm-bind-1/run01';Q=E/'grm-5-diag-1/run01';SR=R/'docs/grm-research-1';SD=R/'docs/grm-5-diag-1';BV=E/'outer-bv-9/main'
assert __debug__ and (ARCHIVE or (X.name=='GRM-BIND-1' and Path.cwd()==X))
sys.dont_write_bytecode=True

if not ARCHIVE:
 for k in 'TMP TEMP TMPDIR TORCH_HOME XDG_CACHE_HOME TORCHINDUCTOR_CACHE_DIR'.split():os.environ[k]=str(X/'tmp')
os.environ.update(MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
import numpy as np
from collections import Counter,defaultdict
MAN='93316dbcda48bbc9f52422dc6536b39059667278bae34693e393d1e5969a6f50'
DIAG='a73e849411dfc5eaa81d177b7fc1174efcd6b90ef8087a2b234d6e5199023a51'
HEAD='9817c97bf5ff4339246729ac8e9b0b103f250271'
START=datetime.datetime.fromisoformat('2026-12-22T11:42:01.691921+08:00')
def now():return datetime.datetime.now().astimezone().isoformat(timespec='seconds')
def sha(b):return hashlib.sha256(b).hexdigest()
def fh(p):return sha(Path(p).read_bytes())
def js(f):return json.loads(Path(f).read_bytes())
def unpack(f):return json.loads(gzip.decompress(Path(f).read_bytes()))
def raw(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'),default=lambda v:v.item()).encode()
def put(p,data):
 assert not ARCHIVE and not (X/'SEAL.json').exists();p=Path(p).resolve();assert X in p.parents or D in p.parents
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
 files=[S/'MANIFEST.json',S/'SEAL.json',R/'configs/rep-outer-official.json',R/'AGENTS.md',R/'docs/CODEX_HANDOFF.md']+[BV/p for p in ('owner.json','status.json','request.json')]
 assert fh(files[0])==js(files[1])['manifest']==MAN
 files.extend([SD/k for k in ('MANIFEST.json','SEAL.json','REPORT.md')])
 assert fh(SD/'MANIFEST.json')==js(SD/'SEAL.json')['manifest']==DIAG
 files.extend(SR/k for k in ['MANIFEST.json','SEAL.json','REPORT.md','REPRODUCE.md','freeze.json','plan.json'])
 assert fh(SR/'MANIFEST.json')==js(SR/'SEAL.json')['manifest']=='d1e9785ad2f3f5c607db85047f3efaf52c8e637733478269707b8b7b184379b0'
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


import random,math,itertools,ast,types
from functools import lru_cache
from fractions import Fraction
sys.path.insert(0,str(X/'handoff/kit'))
import binding as B
SEEDS=[51023,61027,71039,81041,91043,101051,111053]
BASES=[7739,21833,39079,50147,62819,73237,91331]
SYM=('B0','BF','BC','BS','T')
NN=('DH','DV')
STEPS=[1024]*5+[8192]
TRANSFER='ordinary entity relation joint size reverse'.split()
STAGES=((2,1024),(3,256),(3,1024),(4,1024),(5,8192))
DOSES=(0,1,4,16,32,96,256,1024)
BUDGET=(0,2,4,8,16,32,64)
TRAIN=[16384,24576,32768,24576,16384,16384]
GATE=[.999,.995,.99,.97,.95,None]
def progress(key,done,total,elapsed,point):
 t=dict(time=now(),since=round(time.time()-START.timestamp(),3),key=key,done=done,total=total,seconds=round(elapsed,4),per_second=round(done/max(elapsed,1e-5),4),eta_s=round((total-done)*elapsed/done,1) if done else None,resume=point,status=safety())
 with (X/'progress.jsonl').open('ab')as o:o.write(raw(t)+b'\n')
 temp=X/'tmp'/str(os.getpid())
 temp.write_bytes(raw(t));temp.replace(X/(key+'.state.json'))
 print(t['time'],key,done,total,t['eta_s'],flush=True)
 assert not (X/'PAUSE').exists()
@lru_cache(None)
def index(path):return js(path/'MANIFEST.json')
@lru_cache(None)
def verified(name,root=S,heavy=False):
 k=name.lower()
 assert not any(i in k for i in ('..','private','l6','challenge','\\',':')) and not k.startswith('/')
 if heavy and root==S:
  import re
  assert re.fullmatch(r'parent\.npz|curriculum/(train|dev)[0-5]\.gz|sealed/(primary|entity|relation|size|ordinary|joint|reverse|retro[0-5])\.gz|train/(DV|DH)/(end\.json|log\.gz|L[0-5]/u\d{5}\.pt)|test/(DH|DV)/(main/b64|curve/[0-5]_\d+_(primary|retro[0-5])_64|transfer/(ordinary|entity|relation|reverse|joint|size)64)\.npz',name),name
 if heavy and root==SD:assert name in ['new.json.gz','grid.json.gz']
 base=(P if root==S else Q) if heavy else root
 f=base/name
 assert f.resolve()==f and base in f.parents
 a,h=index(root)['external' if heavy else 'local'][name]
 assert f.stat().st_size==a and fh(f)==h,name
 return f
def parent(name):return verified(name,S,True)
def stage(l,u):return f'L{l}/u{u:05d}'
def network_path(arm,l,u):
 s=stage(l,u)
 w=js(verified('weights.json'))['locks'][arm]
 end=parent('train/'+arm+'/end.json')
 assert w['hash']==fh(end)
 f=parent(f'train/{arm}/{s}.pt')
 assert js(end)['weights'][s]==index(S)['external'][f.relative_to(P).as_posix()][1]
 return f
@lru_cache(None)
def engine(neural=False):
 b=types.ModuleType('base5');b.np=np;b.SEEDS=BASES;b.time=time;b.math=math;b.enc=raw
 sys.modules['base5']=b
 def attach(name):
  f=verified(name+'.py');m=types.ModuleType(name);m.__file__=str(f)
  sys.modules[name]=m;exec(compile(f.read_bytes(),str(f),'exec'),m.__dict__);return m
 m=attach('machine')
 assert m.OPS==B.OPS and m.LIM==8
 file=parent('parent.npz')
 assert fh(file)==js(verified('frozen.json'))['table']
 with np.load(file,allow_pickle=False)as z:
  assert z['seeds'].tolist()==BASES and np.all(z['best']==z['best'][:,:1])
  m.Batch.cat=z['best'][:,0].copy();m.Batch.vectors=z['vec'].astype('f')
 if not neural:return m
 p=attach('policy');p.torch.set_grad_enabled(False)
 assert p.torch.get_num_threads()==1
 return p
def loadnet(p,arm,l,u):
 net=p.load(arm,network_path(arm,l,u))
 assert list(net.seeds)==SEEDS and not net.training and not any(o.requires_grad for o in net.parameters())
 return net
def funcs(mod,names,**kw):
 f=verified(mod+'.py');t=ast.parse(f.read_text('utf-8-sig'))
 t.body=[node for node in t.body if isinstance(node,ast.FunctionDef)and node.name in names.split()]
 env=dict(np=np,random=random,Fraction=Fraction,combinations=itertools.combinations,permutations=itertools.permutations,**kw)
 exec(compile(t,str(f),'exec'),env)
 return types.SimpleNamespace(**env)
def world():return funcs('world','effects scalar simple optimize exact norm record rc draw qbase family random_question primary')
def teacher(m):return funcs('mentor','expression program',OP=m.OP,END=m.END)
def dataset(name):
 f=parent(('curriculum/'if name.startswith(('dev','train'))else 'sealed/')+name+'.gz')
 assert fh(f)==js(verified('split.json'))[name]['file']
 return unpack(f)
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
def start():
 tic=time.perf_counter();z=protected();assert z['head']==HEAD
 assert git('rev-parse','HEAD^').startswith('d18426ad') and git('rev-parse','HEAD^^').startswith('2b2da61c')
 assert git('diff','HEAD','--','configs/rep-outer-official.json','docs/grm-5','docs/grm-5-diag-1','docs/grm-research-1')==''
 assert not D.exists()
 p=engine(True)
 print(z['dirty'],safety())
 files={}
 def take(f):files[f.relative_to(W).as_posix()]=fh(f)
 for root,keys in [(S,'REPORT.md REPRODUCE.md METHOD.md plan.json split.json world.py policy.py mentor.py machine.py driver.py blind.py train5.py frozen.json weights.json tables/learning.csv tables/retro-goals.csv tables/transfer.csv tables/stages.csv tables/primary-curve.csv'),(SD,'REPORT.md METHOD.md REPRODUCE.md plan.json analysis-lock.json'),(SR,'REPORT.md METHOD.md REPRODUCE.md plan.json freeze.json assoc.py factor.py induce.py')]:
  for k in keys.split():take(verified(k,root))
 for l in range(6):
  for name in ('dev','train','retro'):take(parent(('sealed/' if name=='retro' else 'curriculum/')+name+str(l)+'.gz'))
 for f in TRANSFER+['primary']:take(parent('sealed/'+f+'.gz'))
 for n in ('new','grid'):take(verified(n+'.json.gz',SD,True))
 take(parent('parent.npz'))
 for arm in NN:
  take(parent('train/'+arm+'/end.json'));take(parent('train/'+arm+'/log.gz'))
  take(parent('test/'+arm+'/main/b64.npz'))
  for k in TRANSFER:take(parent(f'test/{arm}/transfer/{k}64.npz'))
  for l,u in enumerate(STEPS):
   for v in sorted(set([0,256,512,1024,u])):
    take(network_path(arm,l,v))
    for k in ('primary',f'retro{l}'):take(parent(f'test/{arm}/curve/{l}_{v}_{k}_64.npz'))
 print('verified',len(files),round(time.perf_counter()-tic,2))
 D.mkdir(parents=True)
 info=dict(t0=START.isoformat(),base=z,branch=git('branch','--show-current'),parents=[git('rev-parse','HEAD^'),git('rev-parse','HEAD^^')],host=platform.platform(),python=sys.version,numpy=np.__version__,torch=p.torch.__version__,threads=p.torch.get_num_threads(),cores=os.cpu_count(),health=safety(),inputs=files,kit={f.relative_to(X).as_posix():fh(f)for f in (X/'handoff').rglob('*')if f.is_file()},zip='49ff574bed7f0be3207996d19ce22c12b0f3dcf9835a4bb861033cb940af9b7d')
 put('base.json',info)
 progress('input',len(files),len(files),time.perf_counter()-tic,'pilot')
if __name__=='__main__':
 with job('preflight'):start()
