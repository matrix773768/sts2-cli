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
BASE='f4f1d42e5f8680a43fd8bcf97d1e73b6dc4eb097'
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
def start():
    import zipfile
    assert not W.exists() and not H.exists()
    first=guard()
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).strip().decode()==BASE
    z=zipfile.ZipFile(Path.home()/'Downloads/COMBAT-FRONTIER-8.zip')
    for name,h in [('COMBAT-FRONTIER-8.md','471cff6ed09b1bbaf5a8ecf57ceb49441824f9c09ec1a03b9062b14f88d9814c'),('f8_score.py','45bad0711186ac6f2fef8d5248fb370739b6b239dc55f49dbc9bd4d4d96575a4')]:
        data=z.read(name);assert hashlib.sha256(data).hexdigest()==h
        put(W/'brief'/name,data)
    q=R/'docs'/F7.name/'FROZEN.json'
    assert digest(q)=='84b3983bc8191e2ed1c1abfa65cd217d6c6bfe2b538b764c13463122900690ad'
    for k,v in get(q)['files'].items():assert digest(ROOT/k)==v,k
    dev=board('hard');held=board('locked')
    assert not({r['donor']for r,b in dev}&{r['donor']for r,b in held})
    assert len(held)==337 and len(dev)==226
    # Pre-assign DEV diagnosis and validation using donor identity alone.
    keys=sorted({r['donor']for r,b in dev},key=lambda v:hashlib.sha256(('dev8-'+v).encode()).digest())
    plan=dict(begin='2027-01-01T11:40:11+08:00',audit=first,lab=keys[:20],reserve=keys[20:],
        held='F7 locked, excluding all w125 aliases by donor. Only historical dev, no protected sets.',
        pilot='one opening per hard stratum, lab only. Historical w125 for interface regression only',
        contracts='fixed fights. No history to actors. Old and new streams disjoint from reprice.')
    pin('BASE',plan,[E/'lab8.py',q,REF,A/'duo2.exe',Z/'hard.gz',Z/'locked.gz',W/'brief/f8_score.py',W/'brief/COMBAT-FRONTIER-8.md'])
    print(plan['audit'],Counter(r['cell']for r,b in dev if r['donor']in plan['reserve']))
    print(subprocess.check_output([sys.executable,'-B',W/'brief/f8_score.py',REF]).decode())
if __name__=='__main__':start()
