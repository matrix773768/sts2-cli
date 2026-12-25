"""Local-only namespace, no historical writer imports."""
from pathlib import Path
import os,sys,shutil,gzip,orjson,hashlib,subprocess,time,datetime,collections,math,csv,json
from collections import Counter,defaultdict
from fractions import Fraction as F
X=Path(__file__).resolve().parent
R=X.parents[1];W=R.parent;A=W/'sts2-assets';L=A/'experiment-logs';K=L/'combat-optimal-1/run01'
D=R/'docs/combat-optimal-1';KIT=W/'CombatLab25/kit/COMBAT-OPTIMAL-1'
K2=L/'combat-kernel-2/run01';CORE=L/'combat-por-2/run01/build/guarded/simulation/crates'
NAMES='FUZZY_WURM_CRAWLER NIBBITS SEAPUNK SHRINKER_BEETLE SLUDGE_SPINNER TOADPOLES CORPSE_SLUGS SLIMES'.split()
IDS=[n+'_WEAK' for n in NAMES]
def sha(b):return hashlib.sha256(b).hexdigest()
def hashfile(f):return sha(f.read_bytes())
def raw(v):return orjson.dumps(v,option=orjson.OPT_SORT_KEYS|orjson.OPT_NON_STR_KEYS)
def read(f):
    b=f.read_bytes()
    return orjson.loads(gzip.decompress(b)if f.suffix=='.gz'else b)
def guard(reserve=3e9):
    free=shutil.disk_usage(K).free
    assert free>70e9+reserve and not (K/'closed.json').exists()
    return free
def put(f,v):
    guard()
    assert K in f.resolve().parents
    f.parent.mkdir(exist_ok=True,parents=True)
    b=v if type(v)==bytes else raw(v)
    if f.suffix=='.gz':b=gzip.compress(b,compresslevel=2,mtime=0)
    if f.exists():assert f.read_bytes()==b,f
    else:
        tmp=f.with_name(f.name+str(os.getpid())+'.partial')
        with tmp.open('xb')as o:o.write(b)
        tmp.rename(f)
    return sha(b)
def table(name,data):
    with (D/(name+'.csv')).open('x',encoding='utf8',newline='')as f:
        w=csv.DictWriter(f,list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
def now():return datetime.datetime.now().astimezone().isoformat(timespec='seconds')
def git(*a):return subprocess.check_output(['git','-C',str(R),*a]).decode().strip()
def source(p):return {f.relative_to(p).as_posix():hashfile(f)for f in p.rglob('*')if f.is_file()}
def native(label='v1'):
    return K/'build'/label/'lab.exe'
def init():
    meta=read(K2/'build/h2/meta.json')
    assert git('rev-parse','HEAD').startswith('dc8f45d7')and not git('diff','--cached','--name-only')
    for commit in ('7eca67dd','6e655ef2','a62b9fae','dc8f45d7'):git('merge-base','--is-ancestor',commit,'HEAD')
    for f in read(R/'experiments/combat-kernel-2/manifest.json')['files'].values():assert hashfile(A/f['path'])==f['sha256']
    assert hashfile(A/meta['binary']['path'])==meta['binary']['sha256']
    assert set(IDS)==set(read(KIT/'LOCK-TEMPLATE.json')['historical_weak_ids'])
    weights=read(K2/'open.json')['runtime']['weights']
    for f,h in weights.items():assert hashfile(A/f)==h
    o=dict(start=now(),branch=git('branch','--show-current'),commit=git('rev-parse','HEAD'),status=git('status','--porcelain','--untracked-files=all'),space=guard(10e9),kit=source(KIT),k2=meta,weights=weights,
     rules={k:source(CORE/k/'src')for k in ['sts2-core','sts2-content']},ids=IDS,first='FuzzyWurmCrawler: deterministic intent, no roster branch, enemy block, player debuff or generated card',engine=source(K2/'build/h2/source'))
    put(K/'open.json',o);print(now(),o['branch'],len(o['engine']),o['space'],flush=True)
if __name__=='__main__':init()
