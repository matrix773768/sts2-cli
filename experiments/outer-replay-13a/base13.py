"""Local paths and checked read-only inputs. No engine or training entry points."""
from pathlib import Path
from hashlib import sha256
from collections import Counter,defaultdict
from functools import lru_cache
from itertools import product,combinations
import gzip,json,os,sys,time,io,csv,shutil
import numpy as np
ROOT=Path(__file__).resolve().parent
REPO=ROOT.parents[1]
E12=ROOT.with_name('outer-replay-12')
ASSET=REPO.parent/'sts2-assets'
LOG=ASSET/'experiment-logs'
WORK=LOG/'outer-replay-13a/main'
OUT=ROOT/'results'
BASE='d5fc47ad203738fa66c356e9119cd47923a5e0e0'
OLD={10:'59b2babd599436a75419a9c2b41891e4b88540c812312077832b4c6eba835f5f',
     11:'3278292486e8885dbc7b7b4801e380ac7bcac92a0044fef65c205e21cd90ce29',
     12:'57d19c65a8782b5ea6fd7bab11d07b73f765a8a78e518bd92e81ee8b7bff424f'}
POL='8833d1c57bc553f31c9f96a2a8f9960481f1ae06569a44b87e6798c845b97973'
ARMS=['V7','Mix-Card','Natural-Card','Mix-Abs','Mix-K4','resource','cap']
INITS=[91061,92317,93871]
MOVES=np.array(list(product(range(4),repeat=3)))
STAGES=['A1early','A1late','A2early','A2late']
def res(n):return ROOT.with_name('outer-replay-'+str(n))/'results'
def job(n):return LOG/('outer-replay-'+str(n))/('night-v3' if n==12 else 'main')
def digest(blob):return sha256(blob).hexdigest()
def sha(p):return digest(p.read_bytes())
def read(p):
    b=p.read_bytes()
    if p.suffix=='.gz':b=gzip.decompress(b)
    try:import orjson
    except ImportError:return json.loads(b)
    return orjson.loads(b)
def rows(p):
    with p.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
def convert(x):
    if isinstance(x,np.ndarray):return x.tolist()
    if isinstance(x,np.generic):return x.item()
    raise TypeError(type(x))
def js(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,allow_nan=False,separators=(',',':'),default=convert)
def sig(x):return digest(js(x).encode())
def publish(path,data):
    assert not (WORK/'closed.json').exists() and shutil.disk_usage(ROOT).free>110_000_000_000
    assert path.is_relative_to(OUT) or path.is_relative_to(WORK)
    if path.exists():
        assert path.read_bytes()==data,path
        return
    path.parent.mkdir(exist_ok=True,parents=True)
    stage=path.with_suffix('.'+str(time.time_ns())+'.stage')
    with stage.open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
    stage.rename(path)
def emit(name,x,base=OUT):
    data=(js(x)+'\n').encode()
    assert b'Users\\' not in data and b'C:/' not in data
    publish(base/name,gzip.compress(data,mtime=0) if name.endswith('.gz') else data)
def table(name,rs):
    assert rs
    s=io.StringIO(newline='')
    w=csv.DictWriter(s,list(dict.fromkeys(k for r in rs for k in r)),lineterminator='\n')
    w.writeheader()
    for row in rs:
        w.writerow({k:js(v) if type(v) in (list,dict,tuple) else round(float(v),10) if isinstance(v,(float,np.floating)) else v for k,v in row.items()})
    data=s.getvalue().encode('utf8')
    publish(OUT/name,gzip.compress(data,mtime=0) if name.endswith('.gz') else data)
def array(name,base=OUT,**kw):
    b=io.BytesIO()
    np.savez_compressed(b,**kw)
    publish(base/name,b.getvalue())
def load(p):
    with np.load(p,allow_pickle=False) as d:return dict(d)
@lru_cache(None)
def manifest(n):
    f=job(n)/'closed.json'
    assert sha(f)==OLD[n]
    d=read(f)
    assert d['active_after']==0 and not d['automatic_promotion']
    assert d['manifest']==sha(res(n)/'manifest.json') and d['inventory']==sha(job(n)/'inventory.json.gz')
    if n==12:assert d['policy']==POL
    else:assert read(res(n)/'config.json')['identity']=='O96-SF8' and read(res(n)/'config.json')['policy']==POL
    return read(res(n)/'manifest.json')
def verified(n,filename):
    f=res(n)/filename
    assert sha(f)==manifest(n)[filename],f
    return f
def ordered(a):
    i=sorted(set(a))
    return i,{s:j for j,s in enumerate(i)}
def index(seq):
    v=0
    for c in seq:v=v*4+int(c)
    return v
def choose(v):
    a=np.asarray(v)
    x=a[...,-64:].reshape((*a.shape[:-1],4,4,4))
    i=a[...,:4].argmin(-1)
    v2=a[...,4:20].reshape((*a.shape[:-1],4,4))
    idx=np.indices(i.shape)
    j=v2[(*idx,i)].argmin(-1)
    g=16*i+4*j+x[(*idx,i,j)].argmin(-1)
    m=16*x.mean((-2,-1)).argmin(-1)+4*x.mean((-3,-1)).argmin(-1)+x.mean((-3,-2)).argmin(-1)
    return dict(M=m,X=a[...,-64:].argmin(-1),G=g)
