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
BASE='ac44678d1d567076cf8c37b08c36a84c8dbb40e9'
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
def init():
    import zipfile
    assert not W.exists() and not H.exists()
    first=guard()
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).strip().decode()==BASE
    z=zipfile.ZipFile(Path.home()/'Downloads/COMBAT-FRONTIER-9.zip')
    assert z.testzip() is None
    brief=W/'brief';s=z.read('SHA256SUMS.txt')
    assert hashlib.sha256(s).hexdigest()=='20f9a10e6b5265ffb234c3a9a44f1e3ff00ae1f5530eac30e0451b933d9b4245'
    put(brief/'SHA256SUMS.txt',s)
    for line in s.decode().splitlines():
        h,file=line.split()
        data=z.read(file)
        assert h==hashlib.sha256(data).hexdigest()and Path(file).name==file
        put(brief/file,data)
        if file.endswith('.py'):
            out=subprocess.check_output([sys.executable,'-B',brief/file,R],cwd=E)
            put(W/'baseline'/(file+'.txt'),out);print(out.decode())
    for f,v in get(V/'FROZEN.json')['inputs'].items():assert digest(ROOT/f)==v
    for k in ['f5.exe','input.json','pin.json']:
        assert digest(G/'build/f8'/k)==digest(Z/'clean/cold7'/k)
        put(H/'build/f8'/k,(G/'build/f8'/k).read_bytes())
    a=get(V/'BASE.json')['plan']
    lab=set(a['lab']);fixed=set(a['reserve']);held={r['donor']for r,b in get(G/'confirm.gz')}
    assert not(lab & fixed or held & (fixed | lab)) and list(map(len,(lab,fixed,held)))==[20,50,51]
    pin('BASE',dict(start='2027-01-01T13:17:42+08:00',first=first,lab=sorted(lab),fixed=sorted(fixed),held=sorted(held),
       split='Only F8 lab for pilot, F8 96 fixed roots for historical transfer without tuning, 51 historical DEV donors held out for whole fights. No new blind claims.',
       objective='Frozen F8 except D and E. Keep resource caps 40000/6000. Common physical worlds, honor abstentions. No future tapes in actors.'),
       [E/'lab9.py',V/'CLOSED.json',V/'FROZEN.json',G/'confirm.gz',U/'roots-reserve.json',U/'roots-lab.json',U/'bin/proto.exe',
        V/'ALIGNED.csv',V/'ADAPTER.csv',*brief.iterdir(),*sorted((W/'baseline').iterdir())])
if __name__=='__main__':init()
