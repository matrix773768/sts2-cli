"""BV8 one-shot research namespace. Times use the one original start, including all engineering."""
import sys,os,time,ctypes,shutil,msvcrt,gzip,csv,json,hashlib,subprocess
from pathlib import Path
try:
    import orjson
except ModuleNotFoundError:
    assert sys.prefix!=sys.base_prefix
    sys.path.append(str(Path(sys.base_prefix)/'Lib/site-packages'))
    import orjson
from contextlib import contextmanager
from datetime import datetime,timezone,timedelta
E=Path(__file__).resolve().parent
R=E.parents[1]
for path in [R/'engine', E.with_name('outer-deploy-1'), E.with_name('outer-route-1')]:
    sys.path.insert(0,str(path))
import od_build as od
from od_build import A,digest,put,CO
from od_run import load,save,guard as power
ROOT=od.Y.parents[1]
U=ROOT/'outer-bv-8/main'
OUT=E/'results'
H=E/'OUTER-BV-8-v2'
P2=ROOT/'outer-route-p2/main'
OR=ROOT/'outer-route-1/main'
CFG=R/'configs/rep-outer-official.json'
BASE='ab20fa95925e09408fb2e009f3a1504af94d16c4'
T0=datetime.fromisoformat('2026-12-19T23:51:23+08:00').timestamp()
DUE=T0+36000
ARMS='LFPT'
def elapsed():return time.time()-T0
def stamp():return datetime.now(timezone(timedelta(hours=8))).isoformat()
def safe():
    power(U)
    assert __debug__ and elapsed()<34500 and not (ROOT/'outer-learn-1').exists()
    assert digest(CFG)=='e8b4e3c0b1b59d6de5752d8023362ee3a224a04944279825499ed0dabc933bee'
def sig(x):
    return hashlib.sha256(orjson.dumps(x,option=orjson.OPT_SORT_KEYS|orjson.OPT_NON_STR_KEYS|orjson.OPT_SERIALIZE_NUMPY)).hexdigest()
def roles():return load(U/'reservation.json')['roles']
def writecsv(p,rows,fields=None):
    rows=list(rows)
    assert fields or rows
    p.parent.mkdir(exist_ok=True,parents=True)
    tmp=p.with_suffix('.partial')
    with tmp.open('x',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields or list(rows[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
    assert not p.exists()
    tmp.rename(p)
def readcsv(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
@contextmanager
def mutex(key):
    with (U/(key+'.lock')).open('a+b') as f:
        f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        yield
def run(main):
    if sys.argv[1:2]==['child']:
        assert sys.stdin.readline().strip()=='begin'
        safe()
        main(*sys.argv[2:])
    else:
        import watch_or
        watch_or.guard=safe;watch_or.U=U
        watch_or.elapsed=elapsed
        watch_or.remaining=lambda:DUE-time.time()-590
        watch_or.__file__=sys.argv[0]
        sys.exit(watch_or.supervise(sys.argv[1:]))
def protect():
    z=load(P2/'closed.json')
    assert z['config']==digest(CFG) and z['status']=='complete'
    for p,h in z['repo'].items():
        assert hashlib.sha256((R/p).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==h,p
    spec=load(CFG)
    for ref in ('actor','value','collector'):
        assert digest(A/spec[ref]['path'])==spec[ref]['sha256']
    from OuterRoute.session import validate
    validate(spec)
    assert not load(od.Y/'stop-after-deploy.json')['auto_learn']
    return spec
