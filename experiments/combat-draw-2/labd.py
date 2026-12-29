"""DRAW-2. The only writable research namespace is run01 of this study."""
from pathlib import Path
import sys,types,os,inspect
BASE=Path(__file__).resolve().parent
sys.path.insert(1,str(BASE.parent/'combat-tree-12'))
import env12 as parent
from env12 import *
HOME=BASE
OUT=LOG/HOME.name/'run01'
DOC=ROOT/'docs'/HOME.name
D1=LOG/'combat-draw-1/run01'
H=parent.OUT/'hive/unified'
SRC=H/'source/src/bin'
HEAD='095de9557266b198d47d27f6b89e169638a6f47f'
PARENT='74bd1fc5b0c8dd2e466afaeb5b6d120c20f270a6b327d5fec2c88432df5cadbf'
LAST='1a4d70eeaaea359b698377e9375b8157fcf4e6264e08b751cbbc3490fd2cedd8'
REG='89131a950727a45fc77ef88f29ea72ad75a6f69f73fb4f06ff797a0df2ab2e78'
PIN='005740cbf97c33c27c5aac4b82020f45c05855a64c5be67279c63f86c27f7a1e'
PRIOR=BASE.parent/'combat-draw-1'
BIND=parent.get('hive/freeze.json')['binds']
TOOL=Path(read(H/'b7/inputs.json')['args'][0]).parent
def guard(start=False):
    z=watch()
    assert z['free']>(75 if start else 72)*10**9 and z['ram']>4*10**9 and z['ac']==1,z
    assert not any((OUT/k).exists()for k in ('closed.json','hold'))
    return z
def verify():
    assert git('rev-parse','HEAD')==HEAD and git('branch','--show-current')==BRANCH
    assert digest(parent.OUT/'closed.json')==PARENT and digest(D1/'closed.json')==LAST
    assert digest(parent.OUT/'hive/freeze.json')==PIN
    assert digest(ROOT/'configs/rep-outer-official.json')==BIND['config']
    assert digest(H/'b7/tree9.exe')==BIND['exe']and digest(H/'b7/inputs.json')==BIND['compiler']
    assert digest(nine.old.OUT/'registry.json')==REG
def save(k,obj):
    guard()
    p=OUT/k
    assert p.resolve()==p and OUT in p.parents and not p.exists(),p
    write(p,obj)
    return digest(p)
def get(k):return read(OUT/k)
def export(name,rows):
    t=DOC/name;assert t.parent==DOC
    b=csvbytes(rows)if isinstance(rows,list)else rows
    if t.exists():assert t.read_bytes()==b
    else:write(t,b)
def code():
    return {f.name:digest(f)for f in sorted(HOME.iterdir())if f.is_file()}
def rustenv():
    gcc=next(TOOL.parent.rglob('*gcc.exe'))
    return dict(os.environ,PATH=str(TOOL)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(OUT/'target'),
         CARGO_HOME=str(OUT/'cargo-home'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(gcc))
def launch():
    verify();assert not git('diff','--cached','--name-only')
    assert digest(H/'b7/pin.json')==BIND['build']
    assert all(digest(BASE.parent/'combat-tree-12'/k)==h for k,h in BIND['code'].items())
    meta=read(H/'b7/inputs.json')
    for key,where in [('rules','rules'),('src','source')]:
        for k,h in meta[key].items():assert digest(H/where/k)==h,k
    version=subprocess.check_output([TOOL/'rustc.exe','-Vv'],text=True)
    assert version==read(D1/'start.json')['rust']
    deps={p.relative_to(H).as_posix():digest(p)for p in (H/'target/release').rglob('*')if p.suffix in ('.dll','.rlib')}
    info('begin',now(),guard(True),BIND['exe'],len(deps),version)
    info('start',save('start.json',dict(at=now(),head=HEAD,initial=git('status','--short'),baseline=PIN,
          parent=PARENT,prior=LAST,inputs=BIND,registry=REG,rustc=version,deps=deps,resources=guard(True),
          plan='NoSL. No training. Locked TREE-12 b7 codec, rules, weights and R12. TREE8 DEV only by world. Isolate H return mass and scheduling, re-open and compare paired differences, M complete shallow prices. No promotion.')))
if __name__=='__main__':launch()
