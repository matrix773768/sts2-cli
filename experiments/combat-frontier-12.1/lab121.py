"""Local F12.1 research storage. Run python -B from this directory."""
import sys, os, zipfile, platform, shutil
from pathlib import Path
E=Path(__file__).resolve().parent
F12=E.with_name('combat-frontier-12')
sys.path.insert(1,str(F12))
import lab12 as f
from lab12 import (read,rows,guard,digest,sig,ROOT,R,CELLS,COLD,Z,orjson,Counter,old,
                    defaultdict,subprocess,time,closing,json,gzip,st,math,io,csv,hashlib)
F=f.W
W=ROOT/E.name
B=W/'brief'
HOME=old.H.parents[1]/E.name/'first'
HEAD='6ea016804b9748cbf1ffee1e92cb121520e98584'
ANCHOR='d6c3eb9cd83af25798742ba9caad1faf48c39ffd'
KB='KB_120_full'
def put(p,b):
    if not __debug__ or W not in p.resolve().parents or (W/'closed.json').exists():raise ValueError(p)
    p.parent.mkdir(exist_ok=True,parents=True)
    if p.exists():
        if p.read_bytes()!=b:raise FileExistsError(p)
        return
    with p.open('xb') as fp:fp.write(b)
def save(p,x):
    b=orjson.dumps(x,option=orjson.OPT_SERIALIZE_NUMPY|orjson.OPT_NON_STR_KEYS)
    put(p,gzip.compress(b,compresslevel=3,mtime=0) if p.suffix=='.gz' else b)
def lock(name,**kw):
    path=W/(name+'.json')
    assert not path.exists()
    save(path,dict(name=name,stamp=guard(),head=HEAD,package=digest(B/'SHA256SUMS'),**kw))
    print(path.name,digest(path))
def git(*args):
    return subprocess.check_output(['git',*args],cwd=R).decode().strip()
def start():
    assert git('rev-parse','HEAD')==git('rev-parse','@{u}')==HEAD
    assert old.branch()=='research/m1-rep-9d2a'
    git('merge-base','--is-ancestor',ANCHOR,HEAD)
    src=Path.home()/'Downloads/COMBAT-FRONTIER-12.1.zip'
    assert digest(src)=='0aea6d7b88399fab5fc84b248ae37096ebb589a6d844e440cc75be8c0474cb35'
    with zipfile.ZipFile(src) as z:
        for n in z.namelist():
            if not n.endswith('/'):assert (B/n.split('/',1)[1]).read_bytes()==z.read(n)
    for s in (B/'SHA256SUMS').read_text().splitlines():
        h,n=s.split();assert h==digest(B/n.lstrip('*'))
    closed=read(F/'closed.json')
    assert digest(F/'ledger.gz')==closed['sha256']=='2580b08b4c4a1e8e898c907df460c3a8e42cf030a8b17b1a572f1eb53a422cad'
    wt=digest(F/'models'/KB/'value.pt')
    assert wt==read(F/'confirmed.json')['weights'][KB]==read(F/'review/restore.json')['artifact'] and wt.startswith('0f67e6f63a8f')
    gpu=subprocess.run(['nvidia-smi','--query-gpu=name,memory.total','--format=csv'],capture_output=True,text=True)
    print(wt,guard(),gpu.stdout)
    lock('start',branch=old.branch(),status=git('status','--short'),anchor=ANCHOR,old_parent=closed['base'],sha=digest(src),
        files={p.relative_to(B).as_posix():digest(p)for p in B.rglob('*')if p.is_file()},split=f.check_split(),
        baseline=[digest(F/'closed.json'),wt,'Plan',digest(F/'receipt.json')],system=[platform.platform(),platform.processor(),os.cpu_count(),gpu.stdout,sys.version],
        startup=[79844618240,'no python/cargo/rustc/f5 at initial inspection'],budget='AC 3.5GB RAM. 75/72/70 decimal GB. BLAS single thread. Pilot before each heavy batch.',
        access='F10/11 DEV split by donor and aliases, first occurrence only. Existing development and fixed panels historical exposed. No W or reserve. Only public data on line. No policy promotion.',
        seen='F12 historical totals and audit, provided read_f12.py outputs. Confirmatory comparison exploratory DEV only.',
        stream='1300,1310,1320 trillion domains for discovery, training/diagnostic labels, independent confirmation. Internal probe streams frozen Plan. Hash priority 121 by public root. Same exogenous keys per pair.',
        sampling='All natural DEV and old forks. Deterministic legal mechanism pool in matching partition for shortfalls. Mechanism challenge separate. Hold out Q5 reversed order at 4 and Q6 joint block with reserve at 2. No tuning on DEV.',
        scoring='Equal roots, differences new minus old. 10000 paired donor cluster resamples PCG64 121 and leave-one-donor. H minus B on common fixed post prices. M minus N by P4 family. Fixed confirmation stratified by room and phase blinded to results.',
        transforms='H0 public, same masks. p clip [0,1], unit weight isotonic LS on comparable queries. Clip m1 nonnegative and to Mp for proved M. Clip m2 to m1^2/p and M m1. Zero both when p=0. Raw, cone, probability only, then combined.',
        logs={p.name:digest(p)for p in W.glob('*.log')})
if __name__=='__main__':start()
