"""Read-only DATA and XL interfaces; isolated REF runtime. Never open DATA pool or terminal streams."""
import os,sys,time,gzip,hashlib,csv,io,json,shutil,tempfile,math,contextlib,ctypes,subprocess,random,traceback
from datetime import datetime
from pathlib import Path
from collections import Counter,defaultdict
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
if sys.prefix!=sys.base_prefix:sys.path.append(str(Path(sys.base_prefix)/'Lib/site-packages'))
import orjson,numpy as np
HERE=Path(__file__).resolve().parent;ARC=HERE.parent.name=='experiments'
W=HERE.parents[2]if ARC else HERE.parent
R=HERE.parents[1]if ARC else W/'sts2-rep';E=R/'experiments'
X=R/'docs/outer-xl-ref-1'if ARC else HERE;A=Path(os.getenv('STS2_ASSET_ROOT',W/'sts2-assets')).resolve()
L=A/'experiment-logs';Y=L/'outer-xl-1/run01';T=W/'OUTER-DATA-1'if not ARC else R/'docs/outer-data-1'
U=L/'outer-data-1/run01';V=L/'outer-bv-8/main';P=L/'grm-bridge-1/run01';G=L/'grm-research-2/run01'
Z=L/'outer-xl-ref-1/run01';XL=W/'OUTER-XL-1'
D=L/'grm-bridge-diag-1/run01';B=L/'outer-bv-9/main'
CPU=Path(sys.base_prefix)/'python.exe';GPU=W/'rep3e-build/venv/Scripts/python.exe'
sys.dont_write_bytecode=True
sys.path.extend(map(str,[R/'engine',X/'handoff',E/'outer-bv-8',E/'outer-route-1',E/'outer-deploy-1']))
def env():
 if not ARC:
  for k in ['TMP','TEMP','TMPDIR','TORCH_HOME','CUDA_CACHE_PATH','XDG_CACHE_HOME','TRITON_CACHE_DIR']:os.environ[k]=str(X/'tmp')
 os.environ['CUBLAS_WORKSPACE_CONFIG']=':4096:8'
 for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS']:os.environ[k]='1'
env()
def raw(v):return orjson.dumps(v,option=orjson.OPT_NON_STR_KEYS|orjson.OPT_SORT_KEYS|orjson.OPT_SERIALIZE_NUMPY,default=lambda x:str(x)if isinstance(x,Path)else x.tolist())
def sha(v):return hashlib.sha256(v).hexdigest()
def sig(v):return sha(raw(v))
def fh(p):
 h=hashlib.sha256()
 with Path(p).open('rb')as f:
  for b in iter(lambda:f.read(2**20),b''):h.update(b)
 return h.hexdigest()
def seed(*args):return int(sig(['REF1',*args])[:15],16)
def read(p):
 p=Path(p);assert p!=U/'pool.gz'
 v=p.read_bytes();return orjson.loads(gzip.decompress(v)if p.suffix=='.gz'else v)
def now():return datetime.now().astimezone().isoformat(timespec='seconds')
def ref(p,root=Z):return dict(path=p.relative_to(root).as_posix(),size=p.stat().st_size,hash=fh(p))
def verify(r,root=Z):
 p=root/r['path'];assert root in p.resolve().parents and p!=U/'pool.gz'
 assert p.stat().st_size==r['size']and fh(p)==r['hash'],p
 return p
def load(r,root=Z):return read(verify(r,root))
def guard(p):
 assert not ARC and (Z in p.resolve().parents or X in p.resolve().parents)
 if Z in p.resolve().parents:assert not(Z/'closed.json').exists()
 assert not(X/'SEAL.json').exists()
 p.parent.mkdir(exist_ok=True,parents=True)
def put(p,z,replace=False):
 guard(p)
 b=z if isinstance(z,bytes)else z.encode()if isinstance(z,str)else raw(z)
 if p.suffix=='.gz':b=gzip.compress(b,compresslevel=2,mtime=0)
 if p.exists()and not replace:assert p.read_bytes()==b,p
 else:
  q=p.with_name(p.name+f'.{os.getpid()}-{time.time_ns()}.partial')
  with q.open('xb')as f:f.write(b);f.flush();os.fsync(f.fileno())
  if replace:
   for i in range(100):
    try:os.replace(q,p);break
    except PermissionError:
     if i==99:raise
     time.sleep(.06)
  else:
   assert fh(q)==sha(b);q.rename(p)
 return sha(b)
def append(p,z):
 guard(p)
 with p.open('ab')as f:f.write(raw(dict(at=now(),**z))+b'\n');f.flush();os.fsync(f.fileno())
def table(p,items):
 rows=list(items);o=io.StringIO(newline='');w=csv.DictWriter(o,list(dict.fromkeys(k for v in rows for k in v)),lineterminator='\n')
 w.writeheader();w.writerows(rows);return put(p,'\ufeff'+o.getvalue())
def getcsv(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def health():
 power=(ctypes.c_ubyte*12)();m=(ctypes.c_ulonglong*8)();m[0]=64
 assert ctypes.windll.kernel32.GetSystemPowerStatus(power) and ctypes.windll.kernel32.GlobalMemoryStatusEx(m)
 return dict(ac=power[0],ram=m[2],free=shutil.disk_usage(A).free,data=read(U/'progress.json')['qualified'],at=now(),pid=os.getpid())
def safe():
 z=health()
 if z['free']<=111e9 or z['ram']<4.8e9 or z['ac']!=1:raise RuntimeError(z)
 assert not read(B/'owner.json')and read(B/'status.json')['state']=='error'
 return z
@contextlib.contextmanager
def lock(name):
 import msvcrt
 p=Z/(name+'.lock');guard(p)
 with p.open('a+b')as f:
  f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
  try:yield
  finally:f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
def git(*a):return subprocess.check_output(['git','--no-optional-locks','-C',R,*a]).decode().strip()
sys.path.insert(0,str(R/'engine/ActOne'))
sys.path.extend([str(XL),str(XL/'handoff')])
BASE='0cde9870153f15e14776d823e2fc4f771c5d46eb'
XLH='00397717fcf417d79bf617e01002669900532019a273eac20e267bad128160cd'
OLD='3afdca54c4878526c1de49837b65c9bd26488da87c60c3b9be0334b48f11089e'
pt=A/read(R/'configs/rep-battle-official.json')['outside']['card_rewards']['path']
def alias(s):return sig(['REF1/ancestor',s])[:24]
def check():
 assert __debug__ and fh(Z/'identity.json')==(Z/'identity.sha256').read_text().split()[0]
 for p,h in read(Z/'identity.json')['pins'].items():assert fh(W/p)==h,p
 return safe()
def init():
 assert git('rev-parse','HEAD')==BASE and fh(Y/'design.json')==XLH and fh(pt)==OLD
 assert read(R/'configs/rep-outer-official.json')['fallback']==dict(card_reward='B-XL@32000',other='REP-5')
 assert read(Y/'control.json')['action']=='pause' and safe()['data']==32768
 for row in (X/'handoff/SHA256SUMS').read_text().splitlines():
  h,n=row.split();assert fh(X/'handoff'/n)==h
 for f,h in read(Y/'implementation.json').items():assert fh(XL/f)==h,f
 src=[pt,R/'configs/rep-outer-official.json',R/'configs/rep-battle-official.json',U/'identity.json',
  *[Y/p for p in ('identity.json','design.json','implementation.json','menu/design.json','menu/panel.gz','partitions.json','banks/menu/index.json','banks/curve/index.json','fits/n8192/complete.json','audit/n8192.json')],
  *[U/f'snapshots/{n}.gz'for n in ('development','n8192','n16384','n32768')],
  *[XL/f for f in read(Y/'implementation.json')],XL/'xlci.py',XL/'handoff/xl_targets.py',
  *(R/'engine/ActOne').glob('*.py'),*(R/'engine/ActOneNatural').glob('*.py'),*(R/'engine/OuterRoute').glob('*.py'),
  *[E/'m1-rep-11c'/f'{f}.json'for f in ('model-index','protocol','development','B-XL-curve')]]
 pins={p.relative_to(W).as_posix():fh(p)for p in src}
 for p,h in read(Y/'identity.json')['pins'].items():
  if p in pins:assert pins[p]==h,p
 design=read(Y/'design.json')
 plan=dict(base=BASE,at=now(),pins=pins,health=safe(),posthoc=True,only=['existing dev menus','existing dev natural curve','certified natural train'],
  doses={n:[t,next(k for j,a,i,c,k in design['work']if (j,a,i,c)==(n,'XS-Ref',0,'parent'))]for n,t in [(8192,1280),(16384,2304),(32768,4608)]},
  seeds=[1117]+design['initialization'][1:],shift=[-.05,-.02,-.01,-.005,-.002,0,.002,.005,.01,.02,.05],
  ci=dict(unit='ancestor',n=10000,seed=260104),selection='fixed, matched and natural BCE minimum at multiples of 256; no menu selection',XL='n8192 frozen only; XL paused',data='32768 reached, locked published snapshots',original=OLD)
 put(Z/'identity.sha256',put(Z/'identity.json',plan)+'  identity.json\n')
 print(len(pins),check())
@contextlib.contextmanager
def job(name):
 with lock('job'):
  h=check();t=time.perf_counter()
  append(Z/'events.jsonl',dict(job=name,stage='start',health=h))
  try:yield
  except BaseException:
   append(Z/'events.jsonl',dict(job=name,stage='interrupted',trace=traceback.format_exc()[-1200:]));raise
  append(Z/'events.jsonl',dict(job=name,stage='end',health=safe(),seconds=time.perf_counter()-t))
def panel():
 rows=load(read(Y/'menu/design.json')['panel'],Y)
 assert len(rows)==len({a['seed']for a in rows})==592
 return [{k:x[k]for k in ('source','act','base','step','seed','query','prefix','refs','cards','boss')}for x in rows]
def legacy():
 import torch,network
 torch.set_num_threads(1)
 m=network.Value()
 d=torch.load(pt,map_location='cpu',weights_only=False)
 assert d['step']==32000 and sum(p.numel()for p in m.parameters())==120457
 m.load_state_dict(d['model'])
 return m.requires_grad_(False).eval()
if __name__=='__main__':init()
