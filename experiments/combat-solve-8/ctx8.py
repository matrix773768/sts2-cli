"""Shared public-state inputs, immutable parent evidence, append-only outputs."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat-solve-7'))
import release7 as prior7
from release7 import *
import access,orjson
import guard8 as watch
from guard8 import gate,elapsed,timestamp
H7,D7,Z7=H,D,Z
H=Path(__file__).resolve().parent;Z=watch.root;D=R/'docs/combat-solve-8';KIT=watch.kit
BASE='b61302998c1607219309bd774f0e8bfece5f878d'
HEAD='57654582f85de76bd681f066976bcad85a0fc679'
assert __debug__ and Z==L/'combat-solve-8/run01'
def save(name,obj):
    p=Z/name
    assert p.resolve()==p and (Z in p.parents or D in p.parents) and not (Z/'closed.json').exists()
    data=obj if type(obj)==bytes else raw(obj)
    if p.suffix=='.gz':data=gzip.compress(data,compresslevel=3,mtime=0)
    if p.exists():assert p.read_bytes()==data,p
    else:
        p.parent.mkdir(parents=True,exist_ok=True)
        tmp=p.with_name(p.name+str(time.time_ns())+'.part')
        with tmp.open('xb')as f:f.write(data)
        gate();tmp.rename(p)
    return sha(data)
def csv8(p,rows):
    buf=io.StringIO();w=csv.DictWriter(buf,list(rows[0]),lineterminator='\n')
    w.writeheader();w.writerows(rows);return save(p,buf.getvalue().encode())
def control(message,phase='mechanics',estimate=0,files=()):
    v=gate()
    save(f'control/{time.time_ns()}.json',dict(phase=phase,next=message,expected_s=estimate,clock=watch.start,at=timestamp(),elapsed=elapsed(),resources=v,
         net=watch.bill['net'],storage=watch.bill['seal'],baseline=BASE,head=HEAD,pins={f:hashfile(Z/f)for f in files}))
@lru_cache(None)
def authorized():
    view=access.load_dev();rows=parent()
    assert len(rows)==8192 and len({x['donor']for x in rows})==2401
    for r in rows:access.require_dev(view,r['entry'],r['donor'])
    return rows
def frames():
    rows=authorized()
    for r,(q,f) in zip(rows,stream(),strict=True):
        assert r==q and r['public']==sha(raw(f))
        yield r,f
def key(r):return sha(raw([r['entry'],r['donor']]))
def preflight():
    v=read(Z/'parent.json');assert v['base']==BASE
    for k,h in v['inputs'].items():assert hashfile(W/k)==h,k
    return authorized()
