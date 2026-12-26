import sys,re
from pathlib import Path
H4s=Path(__file__).resolve().parent
sys.path.insert(0,str(H4s.parent/'combat-solve-3'))
from ctx3s import *
from run4s import gate,root as Z4s
D4s=R/'docs/combat-solve-4'
KIT4s=KITss.parent/'COMBAT-SOLVE-4'
BASE4s='c8b8d612554eb320ec6a70a01e11cc4b10a8f547'
NATIVE=J/'build/g3'
CR=L/'combat-por-2/run01/build/guarded/simulation/crates'
CC=CR/'sts2-content/src/cards'
CORE=CR/'sts2-core/src'
assert Z4s==L/'combat-solve-4/run01' and __debug__
def put4s(name,obj):
    p=Z4s/name
    assert p.resolve()==p and (Z4s in p.parents or D4s in p.parents) and not (Z4s/'closed.json').exists()
    data=obj if type(obj)==bytes else raw(obj)
    if p.suffix=='.gz':data=gzip.compress(data,compresslevel=3,mtime=0)
    if p.exists():assert p.read_bytes()==data,p
    else:
        p.parent.mkdir(parents=True,exist_ok=True)
        tmp=p.with_name(p.name+str(time.time_ns())+'.part')
        with tmp.open('xb')as f:f.write(data)
        gate();tmp.rename(p)
    return sha(data)
def table(p,rows):
    buf=io.StringIO();w=csv.DictWriter(buf,list(rows[0]),lineterminator='\n')
    w.writeheader();w.writerows(rows);return put4s(p,buf.getvalue().encode())
def src4s():
    return {p.name:hashfile(p)for p in H4s.iterdir()if p.suffix in ('.py','.rs')}
LIB=R/'engine/combat-math-engine'
TOOLS=Path(read(Z3s/'build/prod/meta.json')['args'][0]).parent
def libs():
    return {f.relative_to(LIB).as_posix():hashfile(f)for f in LIB.rglob('*')if f.is_file()and 'target'not in f.parts}
