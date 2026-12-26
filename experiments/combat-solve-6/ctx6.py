import sys,copy,itertools,zipfile,re
from pathlib import Path
H6=Path(__file__).resolve().parent
sys.path.insert(0,str(H6.parent/'combat-solve-5'))
from batch_s5 import *
from fixed_s5 import New,BoundGame, fixed,locked5,SECOND
from guard6 import gate,root as Z6
H5,D5,Z5=H,D,Z
H=H6;Z=Z6;D=R/'docs/combat-solve-6'
KIT=KIT.parent/'COMBAT-SOLVE-6'
BASE='41c621365e9949e303aff18b0a572ac101b14120'
assert __debug__ and Z==L/'combat-solve-6/run01'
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
