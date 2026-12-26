import sys,copy,itertools,zipfile,re
from pathlib import Path
H7=Path(__file__).resolve().parent
sys.path.insert(0,str(H7.parent/'combat-solve-6'))
import scope6 as prev
from scope6 import *
H6,D6,Z6=H,D,Z
from guard7 import gate,root as Z7
H=H7;Z=Z7;D=R/'docs/combat-solve-7'
KIT=KIT.parent/'COMBAT-SOLVE-7'
BASE='e036fbc757f8481194c0bb29e37d8286ade36003'
assert __debug__ and Z==L/'combat-solve-7/run01'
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
def csv5(p,rows):
    buf=io.StringIO();w=csv.DictWriter(buf,list(rows[0]),lineterminator='\n')
    w.writeheader();w.writerows(rows);return save(p,buf.getvalue().encode())
