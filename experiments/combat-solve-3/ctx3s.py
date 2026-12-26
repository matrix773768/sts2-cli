import sys,re
from pathlib import Path
H3s=Path(__file__).resolve().parent
sys.path.insert(0,str(H3s.parent/'combat-solve-2'))
from ctxss import *
from run3s import gate,root as Z3s
D3s=R/'docs/combat-solve-3'
KIT3s=KITss.parent/'COMBAT-SOLVE-3'
BASE3s='29a4b86695da1c9840e61116a5a1b1a831e6c273'
NATIVE=J/'build/g3'
CR=L/'combat-por-2/run01/build/guarded/simulation/crates'
CC=CR/'sts2-content/src/cards'
CORE=CR/'sts2-core/src'
assert Z3s==L/'combat-solve-3/run01' and __debug__
def put3s(name,obj):
    p=Z3s/name
    assert p.resolve()==p and (Z3s in p.parents or D3s in p.parents) and not (Z3s/'closed.json').exists()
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
    w.writeheader();w.writerows(rows);return put3s(p,buf.getvalue().encode())
def src3s():
    return {p.name:hashfile(p)for p in H3s.iterdir()if p.suffix in ('.py','.rs')}
def gen3s(tag,src):
    prev=read(M/'build/q1/meta.json')
    folder=Z3s/'build'/tag
    if (folder/'meta.json').exists():
        assert hashfile(folder/'code.rs')==sha(src.encode());return
    digest=put3s(folder/'code.rs',src.encode())
    exe=folder/'roll.exe';args=prev['args'][:-3]+[str(folder/'code.rs'),'-o',str(exe)]
    assert hashfile(Path(args[0]))==opening2()['toolchain']
    t=time.monotonic()
    log=folder/f'{time.time_ns()}.log'
    with log.open('xb')as f:
        r=subprocess.run(args,cwd=folder,env=dict(os.environ,PATH=str(Path(args[0]).parent)+os.pathsep+os.environ['PATH']),stdout=f,stderr=-2)
    if r.returncode:print(log.read_text(errors='replace')[:2000]);r.check_returncode()
    put3s(folder/'meta.json',dict(src=digest,args=args,binary=hashfile(exe),seconds=time.monotonic()-t))
class Engine3s(pair.Candidate):
    def __init__(self,tag):
        path=Z3s/f'build/{tag}/roll.exe'
        assert hashfile(path)==read(path.parent/'meta.json')['binary']
        self.p=subprocess.Popen([path],stdin=-1,stdout=-1)
