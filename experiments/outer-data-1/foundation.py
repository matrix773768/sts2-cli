"""OUTER-DATA-1. File formats and narrow access to the frozen environment."""
import os,sys,hashlib,math,shutil,io,csv,json,gzip,time,ctypes,subprocess,contextlib,random,traceback
from datetime import datetime
from pathlib import Path
from collections import Counter,defaultdict
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor,as_completed
import orjson
HERE=Path(__file__).resolve().parent
ARC=HERE.parent.name=='experiments'
W=HERE.parents[2] if ARC else HERE.parent
R=W/'sts2-rep' if not ARC else HERE.parents[1]
X=R/'docs/outer-data-1' if ARC else HERE
H=X/'handoff';E=R/'experiments'
A=Path(os.getenv('STS2_ASSET_ROOT',W/'sts2-assets')).resolve()
L=A/'experiment-logs';U=L/'outer-data-1/run01'
V=L/'outer-bv-8/main';B=L/'outer-bv-9/main';G=L/'grm-research-2/run01'
P=L/'grm-bridge-1/run01';D=L/'grm-bridge-diag-1/run01'
BATCH=128;TARGET=32768;CUTS=(2048,4096,8192,16384,32768)
HEAD='0cde9870153f15e14776d823e2fc4f771c5d46eb'
ZIPHASH='9e343abf97e51230e27483040e4118c41f00df98c94b005affe67594e17584fe'
START='2026-12-23T12:16:43+08:00'
assert __debug__ and (ARC or HERE.name=='OUTER-DATA-1')
sys.dont_write_bytecode=True
for k in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS','BLIS_NUM_THREADS']:os.environ[k]='1'
def temps():
 if not ARC:
  for k in ['TEMP','TMP','TMPDIR','TORCH_HOME','XDG_CACHE_HOME','CUDA_CACHE_PATH','TORCHINDUCTOR_CACHE_DIR']:os.environ[k]=str(X/'tmp')
temps()
for route in [R/'engine',E/'outer-deploy-1',E/'outer-route-1',E/'bv-diag-1',E/'outer-bv-8',E/'outer-bv-9']:
 sys.path.append(str(route))
def now():return datetime.now().astimezone().isoformat(timespec='seconds')
def elapsed():return round(time.time()-datetime.fromisoformat(START).timestamp(),3)
def raw(v):return orjson.dumps(v,option=orjson.OPT_SORT_KEYS|orjson.OPT_SERIALIZE_NUMPY|orjson.OPT_NON_STR_KEYS,default=lambda x:str(x)if isinstance(x,Path)else x.tolist())
def sha(b):return hashlib.sha256(b).hexdigest()
def sig(x):return sha(raw(x))
def fh(p):
 h=hashlib.sha256()
 with Path(p).open('rb')as f:
  for buf in iter(lambda:f.read(1048576),b''):h.update(buf)
 return h.hexdigest()
def read(p):
 p=Path(p);b=p.read_bytes()
 return orjson.loads(gzip.decompress(b)if p.suffix=='.gz'else b)
def path0(p):return Path(str(Path(p).resolve()).removeprefix(chr(92)*2+'?'+chr(92)))
def access(p):
 p=path0(p);assert not ARC and (U in p.parents or X in p.parents)
 if U in p.parents:assert not (U/'closed.json').exists()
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
 p=access(U/'events.jsonl')
 with p.open('ab')as out:
  out.write(raw(dict(at=now(),elapsed=elapsed(),name=name,**kw))+b'\n')
  out.flush();os.fsync(out.fileno())
def table(p,items):
 rows=list(items);assert rows
 o=io.StringIO(newline='');w=csv.DictWriter(o,list(dict.fromkeys(k for row in rows for k in row)),lineterminator='\n')
 w.writeheader();w.writerows(rows);return put(p,'\ufeff'+o.getvalue())
def bind(p,root=U):
 return dict(path=p.relative_to(root).as_posix(),size=p.stat().st_size,hash=fh(p))
def resolve(r,root=U):
 p=root/r['path'];assert root in path0(p).parents and r.get('size',p.stat().st_size)==p.stat().st_size and r['hash']==fh(p),p
 return p
def load(r,root=U):return read(resolve(r,root))
def git(*a):return subprocess.check_output(['git','--no-optional-locks','-C',R,*a]).decode('utf8').strip()
def health():
 s=(ctypes.c_ubyte*12)();assert ctypes.windll.kernel32.GetSystemPowerStatus(s)
 m=(ctypes.c_ulonglong*8)();m[0]=64;assert ctypes.windll.kernel32.GlobalMemoryStatusEx(m)
 w=(ctypes.c_ulonglong*12)();w[0]=80;assert ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),w,80)
 return dict(at=now(),ac=s[0],ram=m[2],total=m[1],rss=w[2],peak=w[1],free=shutil.disk_usage(A).free,pid=os.getpid())
def safe():
 z=health()
 if z['free']<=110_000_000_000 or z['ram']<3900_000_000 or z['ac']!=1:raise RuntimeError(('resource stop',z))
 assert not read(B/'owner.json')and read(B/'status.json')['state']=='error'and not (U/'closed.json').exists()
 return z
@contextlib.contextmanager
def writer():
 import msvcrt
 assert not ARC
 U.mkdir(parents=True,exist_ok=True)
 with access(U/'writer.lock').open('a+b')as f:
  f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
  try:yield
  finally:f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
def check(ref):
 p=A/ref['path'];assert A in path0(p).parents and fh(p)==ref['sha256'],p
 return p
def pins():
 o=read(R/'configs/rep-outer-official.json');b=read(R/'configs/rep-battle-official.json')
 assert (o['id'],o['version'],o['player'],o['ascension'],o['save_load'],o['hard_rooms'])==('P2','0.113.0','Ironclad',10,False,['act2/Elite','act2/Boss'])
 assert o['battle_sha256']==fh(R/'configs/rep-battle-official.json')and b['outside']['card_rewards']['step']==32000
 from OuterRoute.session import validate
 validate(o)
 paths=[R/'configs/rep-outer-official.json',R/'configs/rep-battle-official.json',R/o['confirmation']['path'],R/'AGENTS.md',R/'docs/CODEX_HANDOFF.md',E/'outer-route-1/results/updated.json.gz',E/'outer-route-1/results/tags.json']
 assert fh(paths[-2])==o['table_sha256']and fh(paths[-1])==o['tags_sha256']
 spec=read(V/'build.json')['binary'];observer=read(L/'outer-route-1/main/observer.json')
 assert spec['sha256']=='0ad357d7da6bd165de01c4add7b7576a680a9b7ac5a981cfcd0c5ab11785f05a'
 for ref in [o['actor'],o['collector'],o['value'],b['engine'],b['jb'],b['b40'],*b['outside'].values(),spec,observer,read(E/'outer-bv-8/results/protocol.json')['backend']['retrace']]:paths.append(check(ref))
 for name in ('cards','relics','potions','monsters'):paths.append(R/f'localization_eng/{name}.json')
 for d in ('engine/OuterRoute','engine/OuterBuild','engine/ActOne','experiments/outer-route-1','experiments/outer-deploy-1','experiments/outer-bv-8','experiments/combat-order-1','experiments/combat-train-1','experiments/grm-research-2'):
  paths.extend((R/d).glob('*.py'))
 for k in ('grm-bridge-1','grm-bridge-diag-1','grm-research-2'):
  doc=R/'docs'/k;ext=L/k/'run01'
  for f in ['closed.json','streams.json','SEAL.json','MANIFEST.json']:paths.append(doc/f)
  assert fh(doc/'closed.json')==fh(ext/'closed.json')==read(doc/'SEAL.json')['closed']
  assert fh(doc/'MANIFEST.json')==read(doc/'SEAL.json')['manifest']
  paths.extend([ext/'closed.json',ext/'inventory.json.gz',ext/'pool.gz'])
 for p in [B/'owner.json',B/'status.json',B/'request.json',V/'build.json',V/'closed.json',V/'inventory.json.gz',L/'outer-route-p2/main/closed.json',E/'outer-bv-8/results/closed.json',L/'outer-route-1/main/observer.json',E/'outer-bv-8/results/protocol.json',E/'outer-bv-8/results/keys.json',L/'combat-order-1/main/train/frozen.json']:
  paths.append(p)
 assert fh(V/'closed.json')==fh(E/'outer-bv-8/results/closed.json') and fh(V/'inventory.json.gz')==read(V/'closed.json')['inventory']
 return {p.relative_to(W).as_posix():fh(p)for p in sorted(set(paths))}
def verify_pins():
 ref=read(U/'identity.json')
 assert git('rev-parse','HEAD')==ref['head']==HEAD and fh(U/'identity.json')==(U/'identity.sha256').read_text().split()[0]
 for name,h in ref['pins'].items():assert fh(W/name)==h,name
 if (U/'release.json').exists():
  z=read(U/'release.json')
  assert z['identity']==fh(U/'identity.json')and fh(U/'release.json')==(U/'release.sha256').read_text().split()[0]
  for k,v in z['code'].items():assert fh(HERE/k)==v,k
 return safe()
def initialize():
 with writer():
  assert not (U/'start.json').exists()
  assert git('rev-parse','HEAD')==HEAD
  for row in (H/'SHA256SUMS').read_text('utf8').splitlines():
   h,n=row.split();assert fh(H/n)==h
  t=safe();dirty=git('status','--short')
  assert dirty=='?? experiments/bv9-entomancer/\n?? experiments/outer-bv-9/' and not git('diff','HEAD')
  pin=pins()
  spec=dict(head=HEAD,branch=git('branch','--show-current'),dirty=dirty,diff=sha(git('diff','HEAD').encode()),pins=pin,zip=ZIPHASH,started=START,
   official=read(R/'configs/rep-outer-official.json'),battle=read(R/'configs/rep-battle-official.json'),instrument=read(V/'build.json')['binary'],
   collector='unchanged natural L, no forced or model actions',features='public-od1/v1 and ActOne frozen entity + reachable map, explicit current-act public boss',limit=2500,
   three_heads=['clear1','reach2','clear2'],sampling='equal roots; chosen projection half; general up to 24; empty side renormalized',pilot=64,goal=TARGET,cuts=CUTS)
  put(U/'build.json',(V/'build.json').read_bytes())
  put(U/'identity.sha256',put(U/'identity.json',spec)+'  identity.json\n')
  put(U/'start.json',dict(at=now(),started=START,resources=t,identity=fh(U/'identity.json'),binary=spec['instrument']['sha256']))
  print(now(),len(pin),verify_pins())
if __name__=='__main__':initialize()
