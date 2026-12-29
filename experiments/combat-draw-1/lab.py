"""DRAW-1 lab. All production inputs and previous experiments are read-only."""
from pathlib import Path
import sys
HOME=Path(__file__).resolve().parent
sys.path.insert(1,str(HOME.parent/'combat-tree-9'))
from local9 import *
import local9 as nine
import build9,types
OUT=LOG/HOME.name/'run01'
DOC=ROOT/'docs'/HOME.name
HEAD='89c09cf9bb3216763722c09c0c80d0ce49fa4013'
PARENT='74bd1fc5b0c8dd2e466afaeb5b6d120c20f270a6b327d5fec2c88432df5cadbf'
LEGACY='c63e5f20e312d170ec5f7e11523f671c23a5f273cf036fb9ae2bcd6a677d281e'
DEV='89131a950727a45fc77ef88f29ea72ad75a6f69f73fb4f06ff797a0df2ab2e78'
PACK='a2e3bfdbe6e4f6abed3f9f60bcc74c096f977175aa0401dae214ea29039be1ce'
KIT=Path('C:/Users/31830/Downloads/COMBAT-DRAW-1.zip')
T12=LOG/'combat-tree-12/run01'
B7=T12/'hive/unified'
A4=nine.OUT/'build'
OP=HOME.parent/'combat-optimal-4'
TOOL=Path(nine.get('build/a4/inputs.json')['args'][0]).parent
def env():
    return dict(os.environ,PATH=str(TOOL)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(OUT/'target'),
        CARGO_HOME=str(OUT/'cargo-home'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(TOOL.parent.rglob('*gcc.exe'))))
def rustc(src,exe,*flags):
    subprocess.run([TOOL/'rustc.exe','--edition=2021','-C','target-cpu=native','-C','opt-level=3',
      '-C','linker='+env()['CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER'],*flags,str(src),'-o',str(exe)],env=env(),cwd=OUT,check=True)
def verify():
    assert git('rev-parse','HEAD')==HEAD and git('branch','--show-current')==BRANCH
    assert digest(T12/'closed.json')==PARENT and digest(nine.OUT/'closed.json')==LEGACY
    assert digest(old.OUT/'registry.json')==DEV
    assert digest(ROOT/'configs/rep-outer-official.json')==nine.get('start.json')['config']
def guard(start=False):
    z=watch()
    assert z['free']>(75 if start else 72)*10**9 and z['ac']==1 and z['ram']>=4*10**9,z
    assert not any((OUT/k).exists() for k in ('hold','closed.json'))
    return z
def save(k,data):
    guard();p=OUT/k
    assert OUT in p.parents and p.resolve()==p and not p.exists(),p
    write(p,data)
    return digest(p)
def get(k):return read(OUT/k)
def export(name,rows):
    t=DOC/name;assert t.parent==DOC
    b=csvbytes(rows)if isinstance(rows,list)else rows
    if t.exists():assert t.read_bytes()==b
    else:write(t,b)
def src_hash():return {p.name:digest(p)for p in sorted(HOME.iterdir())if p.is_file()}
def check_bin(base,tag):
    pin=read(base/tag/'pin.json')
    assert digest(base/tag/'inputs.json')==pin['input'] and digest(base/tag/'tree9.exe')==pin['exe']
    assert digest(build9.network())==pin['model']
    return pin
def launch():
    verify();assert not git('diff','--cached','--name-only')
    assert digest(KIT)==PACK
    assert digest(old.OUT/'closed.json')==nine.get('start.json')['old']
    assert git('rev-parse','f5ad70e3ce30c90b5737a6c2c61445d23c43e538')=='f5ad70e3ce30c90b5737a6c2c61445d23c43e538'
    with zipfile.ZipFile(KIT)as z:
        root='COMBAT-DRAW-1/'
        rawlist=z.read(root+'SHA256SUMS.txt')
        for line in rawlist.decode().splitlines():
            h,k=line.split();v=z.read(root+k)
            assert k in ('COMBAT-DRAW-1.md','reference/README.md','reference/draw_overlap.py','reference/verify_reference.py','reference/hands.csv','reference/roots.csv')
            assert sha(v)==h
            if not (OUT/'kit'/k).exists():save('kit/'+k,v)
            assert digest(OUT/'kit'/k)==h
        if not (OUT/'kit/SHA256SUMS.txt').exists():save('kit/SHA256SUMS.txt',rawlist)
    rust=subprocess.check_output([TOOL/'rustc.exe','-Vv'],text=True)
    info('toolchain',rust,guard(True))
    assert rust==nine.get('start.json')['rust']
    state=dict(start=now(),head=HEAD,branch=BRANCH,initial=git('status','--short'),parent=PARENT,legacy=LEGACY,
        a4=check_bin(A4,'a4'),b7=check_bin(B7,'b7'),role=old.get('registry.json')['use'],registry=DEV,
        kit=PACK,python=sys.version,rust=rust,config=digest(ROOT/'configs/rep-outer-official.json'),resources=guard(True))
    info('role',state['role'],save('start.json',state))
def toy():
    verify();d=OUT/'kit/reference'
    for name,args in [('original',['draw_overlap.py','--verify']),('independent',['verify_reference.py','--physical'])]:
        text=subprocess.check_output([sys.executable,'-B','-X','utf8',*args],cwd=d)
        info(text.decode('utf8'));save('reference/'+name+'.txt',text)
if __name__=='__main__':{'launch':launch,'toy':toy}[sys.argv[1]]()
