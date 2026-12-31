"""Workspace, provenance and experiment management. Historical TREE8 DEV only."""
import sys,time,os,json,hashlib,zipfile,subprocess,gzip,shutil,inspect,orjson,statistics,csv
from collections import Counter,defaultdict
from contextlib import closing,ExitStack
from pathlib import Path
X=Path(__file__).resolve().parent
sys.path.insert(0,str(X.parent/'combat-frontier-4'))
import habitat4 as prev
from habitat4 import R,be,port,bind,ref,fac,digest,get,rows,save,now,free
sys.path.insert(0,str(X))
D=R/'docs'/X.name
W=R.parent/X.name
L=be.LOG;A=L.parent
HOST=L/X.name/'run01'
ARCH=W
ASSETS=HOST
if os.environ.get('F5_REPLAY'):
    suffix=os.environ['F5_REPLAY']
    assert suffix.isidentifier() and len(suffix)<32
    W=R.parent/(X.name+'-'+suffix)
    HOST=L/X.name/('replay-'+suffix)
H2=L/'combat-kernel-2/run01/build/h2'
BIN=H2/'kernel.exe'
BASE='c511202e2a0f8b3b01a90a3b54489b77439c9f22'
pv=port.api.pv
LOCK=get(H2/'meta.json')
PC=dict(cap=192,challenge=2,dose=2,guard=True,identity=True,mode=2,pack=True,trace=False,variant=6,nticks=True,nshare=False,kernel=0,micro=0)
CELLS=[str(i)+c for i in (1,2)for c in ('Weak','Normal','Elite','Boss')]
def guard(start=False):
    r=be.watch()
    assert __debug__ and r['free']>1e9*(75 if start else 72)and r['ac']and r['ram']>3500000000,r
    assert not any((folder/key).exists()for folder in [W,HOST] for key in ['closed.json','hold'])
    return r
def setup():
    bind(ref.setup,OUT=HOST,guard=guard)()
def encode(x):return orjson.dumps(x,option=orjson.OPT_SORT_KEYS|orjson.OPT_NON_STR_KEYS|orjson.OPT_SERIALIZE_NUMPY)
def sig(x):return hashlib.sha256(encode(x)).hexdigest()
def record(path,data):
    guard()
    assert any(d in path.resolve().parents for d in [D,W,HOST]),path
    path.parent.mkdir(parents=True,exist_ok=True)
    s=encode(data)
    with path.open('xb')as f:f.write(gzip.compress(s,compresslevel=3,mtime=0)if path.suffix=='.gz'else s+b'\n')
def lock(label,plan,extras=()):
    paths=[p for p in X.iterdir()if p.is_file()]+list(extras)
    record(D/(label+'.json'),dict(base=BASE,time=now(),resources=guard(True),plan=plan,
        files={p.relative_to(R.parent).as_posix():digest(p)for p in paths}))
def table(name,records):
    out=D/f'{name}.csv'
    assert not out.exists()
    save(out,list(records))
def select(group):
    return sorted(be.r1.get('roles.json')['groups'][group].values(),key=lambda t:(CELLS.index(t['cell']),sig(['F5.1',t['id']])))
def historical():
    old=get(D.parent/'combat-frontier-4/MIGRATION.json')['plan']['rows']
    cases=[old[i] for i in (72,8,12,18)]
    assert all(r in select('e')for r in cases)
    return cases
def prefix(r,probe):
    assert digest(L/f"combat-tree-8-night/run01/p2/dev/{r['i']:04}.gz")==r['prefix']
    a=pv.from_p2(probe,'dev',(r['i'],r['j']))
    assert str(a['prefix']['act'])+a['prefix']['room']==r['cell']
    assert r in select('t')+select('h')+historical()
    assert a['donor']==pv.sha(pv.get(f"p2/dev/{r['i']:04}.gz")['master'].encode())[:16]
    return a
def pilot():return [next(r for r in select('t')if r['cell']==c)for c in ('1Normal','2Boss')]
def dev():return select('t')
def sample():
    pool=select('h')
    return [r for c in CELLS for r in [t for t in pool if t['cell']==c][:4]]
def intake():
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip()==BASE
    assert not W.exists()and not HOST.exists()
    guard(True)
    kit=Path.home()/'Downloads/COMBAT-FRONTIER-5.zip'
    assert digest(kit)=='89b35c3ebbdc0557f0f1ef0812082aee9a27a6f59c50e8d5917774a40b215ce8'
    with zipfile.ZipFile(kit)as f:
        assert not f.testzip()
        for line in f.read('SHA256SUMS').decode().splitlines():
            h,n=line.split();assert hashlib.sha256(f.read(n)).hexdigest()==h
    assert be.r1.rolebook_r()==be.r1.get('roles.json') and len(sample())==32
    for field in ('i','prefix','donor'):
        assert not {r[field]for r in sample()}&{r[field]for r in dev()}
    assert digest(BIN)==LOCK['binary']['sha256']
    for n,h in LOCK['modified'].items():assert digest(H2/'source'/n)==h
    assert get(L/'combat-optimal-4/run01/lock.json')['confirmation_lock']['code_and_weights']['cfg'][0]==PC
    cfg=bind(ref.verify,guard=guard)()
    W.mkdir();HOST.mkdir(parents=True)
    record(W/'inputs.json',dict(base=BASE,cfg=cfg,pc=PC,kit=digest(kit),p=LOCK['binary'],pilot=pilot(),dev=dev(),terms=be.r1.get('roles.json')['terms'],
         tree=be.r1.OUT.relative_to(R.parent).as_posix(),time=now(),start="2026-12-31T14:06:30Z",power=guard()))
    print(guard(),[r['id']for r in pilot()],len(dev()),len(sample()),len({x['donor']for x in sample()}))
if __name__=='__main__':intake()
