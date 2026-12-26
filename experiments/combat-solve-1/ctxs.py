import sys
from pathlib import Path
Hs=Path(__file__).resolve().parent
sys.path.insert(0,str(Hs.parent/'combat-math-5'))
from ctx5 import *
from runs import gate,root as Zs
Ds=R/'docs/combat-solve-1'
KITs=KIT5.parent/'COMBAT-SOLVE-1'
PILOT=KITs/'COMBAT-SOLVE-pilot'
BASEs='76649075f865119d3c637351a4d1b5eab44bc3c5'
assert Zs==L/'combat-solve-1/run01' and __debug__
def puts(name,obj):
    p=Zs/name
    assert p.resolve()==p and (Zs in p.parents or Ds in p.parents) and not (Zs/'closed.json').exists()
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
    w.writeheader();w.writerows(rows);return puts(p,buf.getvalue().encode())
def srcs():
    return {p.name:hashfile(p)for p in Hs.iterdir()if p.suffix in ('.py','.rs')}
def gens(tag,src):
    prev=read(M/'build/q1/meta.json')
    folder=Zs/'build'/tag
    if (folder/'meta.json').exists():
        assert hashfile(folder/'code.rs')==sha(src.encode());return
    digest=puts(folder/'code.rs',src.encode())
    exe=folder/'roll.exe';args=prev['args'][:-3]+[str(folder/'code.rs'),'-o',str(exe)]
    assert hashfile(Path(args[0]))==opening2()['toolchain']
    t=time.monotonic()
    log=folder/f'{time.time_ns()}.log'
    with log.open('xb')as f:
        r=subprocess.run(args,cwd=folder,env=dict(os.environ,PATH=str(Path(args[0]).parent)+os.pathsep+os.environ['PATH']),stdout=f,stderr=-2)
    if r.returncode:print(log.read_text(errors='replace')[:2000]);r.check_returncode()
    puts(folder/'meta.json',dict(src=digest,args=args,binary=hashfile(exe),seconds=time.monotonic()-t))
class Engines(pair.Candidate):
    def __init__(self,tag):
        path=Zs/f'build/{tag}/roll.exe'
        assert hashfile(path)==read(path.parent/'meta.json')['binary']
        self.p=subprocess.Popen([path],stdin=-1,stdout=-1)
