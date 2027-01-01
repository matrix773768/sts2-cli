"""Run bookkeeping. Run all scripts with python -B and UTF-8."""
from pathlib import Path
import sys,os,json,csv,gzip,subprocess,time,shutil,datetime,hashlib,ctypes,io,itertools,collections,statistics as st,math
from fractions import Fraction as F
from contextlib import closing
from collections import Counter, defaultdict
E=Path(__file__).resolve().parent
R=E.parents[1]; ROOT=R.parent
W=ROOT/E.name;D=R/'docs'/E.name
H=ROOT/'sts2-assets/experiment-logs'/E.name/'first'
A=ROOT/'combat-frontier-2'
F7=E.parent/'combat-frontier-7';Y=ROOT/F7.name;Z=H.parents[1]/F7.name/'run01'
BASE='7064cd827d1f5d9cf8708e9481f7b39674860009'
BIN=ROOT/'infra3a-tools/build-rustup/toolchains/stable-x86_64-pc-windows-gnu/bin'
REF=R/'docs/combat-frontier-2b/SEAPUNK-PROOF.csv'
CELLS=('1Elite','1Boss','2Elite','2Boss')
def get(p):
    return json.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz'else p.read_bytes())
def rows(p):
    with p.open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def digest(p):
    h=hashlib.sha256()
    with p.open('rb')as f:
        while b:=f.read(2**20):h.update(b)
    return h.hexdigest()
def put(p,b):
    assert __debug__ and not (W/'closed.json').exists() and any(x in p.resolve().parents for x in [W,D,H]),p
    p.parent.mkdir(parents=True,exist_ok=True)
    if not p.exists():
        with p.open('xb')as f:f.write(b)
    else:assert p.read_bytes()==b,p
def log(p,x):
    b=json.dumps(x,ensure_ascii=False,sort_keys=True,allow_nan=False,separators=(',',':')).encode()+b'\n'
    put(p,gzip.compress(b,compresslevel=3,mtime=0)if p.suffix=='.gz'else b)
def table(k,x):
    x=list(x);s=io.StringIO()
    w=csv.DictWriter(s,fieldnames=list(x[0]),lineterminator='\n')
    w.writeheader();w.writerows(x)
    put(D/(k+'.csv'),s.getvalue().encode())
def guard(launch=True):
    b=ctypes.create_string_buffer(64);b[0]=bytes([64])
    assert ctypes.windll.kernel32.GlobalMemoryStatusEx(b)
    ram=int.from_bytes(b.raw[16:24],'little')
    assert ctypes.windll.kernel32.GetSystemPowerStatus(b)
    free=shutil.disk_usage(ROOT).free
    state=dict(at=datetime.datetime.now().astimezone().isoformat(),clock=time.monotonic(),free=free,ram=ram,ac=b.raw[0])
    assert __debug__ and state['ac']==1 and free>(75 if launch else 72)*10**9 and ram>3500000000,state
    return state
def tick(tag,launch=False):
    state=guard(launch)
    log(H/'clock'/f'{tag}_{time.time_ns()}.json',state)
    return state
def pin(name,plan,files):
    log(D/(name+'.json'),dict(start=guard(),base=BASE,plan=plan,
         inputs={f.relative_to(ROOT).as_posix():digest(f) for f in files}))
def verify(name):
    d=get(D/(name+'.json'))
    for k,v in d['inputs'].items():assert digest(ROOT/k)==v,k
    return d['plan']
def board(n):return get(Z/f'{n}.gz')

X=E.parent/'combat-frontier-8';U=ROOT/X.name;V=D.parent/X.name;G=H.parents[1]/X.name/'first'
sys.path.insert(1,str(X))

E9=E.parent/'combat-frontier-9';W9=ROOT/E9.name;D9=D.parent/E9.name;H9=H.parents[1]/E9.name/'first'
sys.path.insert(1,str(E9))
def sig(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def init():
    import zipfile
    t=guard()
    assert not W.exists() and not H.exists()
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).strip().decode()==BASE
    p=Path.home()/'Downloads/COMBAT-FRONTIER-10.zip'
    assert digest(p)=='838789108712f81d77f2a9707d9ed913cacb0d8b92c4ca453c117f9d932dca1d'
    brief=W/'brief'
    with zipfile.ZipFile(p)as a:
        for f in a.namelist():
            assert f==Path(f).name
            put(brief/f,a.read(f))
    for line in (brief/'SHA256SUMS.txt').read_text().splitlines():
        h,k=line.split();assert digest(brief/k)==h
    run=lambda *args:subprocess.check_output([sys.executable,'-B',*args],cwd=R)
    assert json.loads(run(brief/'f9_label_audit.py',R))==get(brief/'f9_audit_expected.json')
    print(run(brief/'f10_pair_check.py','--self-test'))
    for k in ('f5.exe','input.json','pin.json'):
        assert digest(H9/'build/f8'/k)==digest(Z/'clean/cold7'/k)
        put(H/'build/f8'/k,(H9/'build/f8'/k).read_bytes())
    for path,v in get(D9/'FROZEN.json')['inputs'].items():assert digest(ROOT/path)==v
    registry=Z.parents[1]/'combat-tree-8-night/run01/registry.json'
    assert digest(registry)=='89131a950727a45fc77ef88f29ea72ad75a6f69f73fb4f06ff797a0df2ab2e78'
    book=get(registry);assert book['use'].startswith('dev unrestricted research')
    people=book['worlds']['dev']
    assert len(people)==192 and len({str(a) for r in people for a in r.values()})==768
    pool=get(Z/'domains.json')
    sources={}
    for name in ['archive','dev','reserve7']:
        for r in pool[name]:
            pair=(r['donor'],r['prefix'])
            assert sources.setdefault(r['i'],pair)==pair
    assert len({v[0]for v in sources.values()})==len({v[1]for v in sources.values()})==192
    hist=get(D9/'BASE.json')['plan'];hold=set(hist['held'])
    dev={r['donor']for r in rows(D9/'ROOT.csv')if int(r['n'])in [21,22,38,64,73,92]}
    sort=lambda seq:sorted(seq,key=lambda k:sig(['F10 groups',k]))
    dev.update(sort(hist['lab'])[:8-len(dev)])
    fixed=set(sort(set(hist['fixed'])-dev)[:32])
    pilot=set(sort(set(hist['lab'])-dev)[:6])
    partition=[];people_by={}
    for i,q in enumerate(people):
        k,h=sources[i]
        g='excluded'if i==125 else 'battle'if k in hold else 'fixed'if k in fixed else 'dev'if k in dev else 'train'
        people_by[k]=g
        partition.append(dict(i=i,donor=k,group=g,source=h,pilot=int(k in pilot),aliases=sig(sorted(map(str,q.values())))))
    assert Counter(people_by.values())==dict(train=100,dev=8,fixed=32,battle=51,excluded=1)
    table('SPLIT',partition)
    selected={}
    for name in ['archive','dev','reserve7']:
        for r in pool[name]:
            g=people_by[r['donor']]
            if g=='excluded' or r['occ']!=1:continue
            if r['cell']not in CELLS and g!='dev':continue
            selected[r['id']]=dict(**r,split=g)
    assert set(k for k,r in selected.items()if r['split']=='battle')=={r['id']for r,b in get(H9/'confirm.gz')}
    log(H/'index.json',selected)
    pin('BASE',dict(first=t,aliases=768,pilot=sorted(pilot),source=book['use'],task=digest(p),counts=Counter(people_by.values()),
        policy='Historical TREE8 DEV only, first occurrence per cell. Prior diagnostic donors permitted for research training only. No formal blind panel.'),
        [D/'SPLIT.csv',H/'index.json',registry,Z/'domains.json',D9/'CLOSED.json',D9/'FROZEN.json',H9/'confirm.gz',*sorted(brief.iterdir()),E/'lab10.py'])
    print(guard(),Counter(r['split']for r in selected.values()))
if __name__=='__main__':init()
