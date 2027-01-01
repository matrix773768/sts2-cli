"""F11 isolated production. Only inherited DEV groups, no automatic promotion."""
import sys,os
from pathlib import Path
E=Path(__file__).resolve().parent
F10=E.with_name('combat-frontier-10')
sys.path.insert(1,str(F10))
import lab10 as l
from lab10 import *
import orjson
OLDW,OLDH,OLDD=W,H,D
E=Path(__file__).resolve().parent
BASE='e819cec734b4269a1a4abf0a6f17e4fb5ca1583e'
W=l.W=ROOT/E.name
D=l.D=R/'docs'/E.name
H=l.H=OLDH.parents[1]/E.name/'first'
l.E=E;l.BASE=BASE
COLD=Z/'clean/cold7'
def branch():
    return subprocess.check_output(['git','branch','--show-current'],cwd=R).strip().decode()
def store(p,x):
    b=orjson.dumps(x,option=orjson.OPT_SERIALIZE_NUMPY|orjson.OPT_NON_STR_KEYS)
    put(p,gzip.compress(b,compresslevel=2,mtime=0) if p.suffix=='.gz' else b)
def read(p):
    return orjson.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes())
def init():
    assert branch()=='research/m1-rep-9d2a' and subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).strip().decode()==BASE
    print(guard())
    rev='1ccac186f45cd5f5a4b5beed8ede5054232e21e7'
    pre='docs/combat-frontier-11/task-v1.1/'
    for path in subprocess.check_output(['git','ls-tree','-r','--name-only',rev,pre],cwd=R).decode().splitlines():
        put(W/'brief'/Path(path).name,subprocess.check_output(['git','cat-file','blob',rev+':'+path],cwd=R))
    for line in (W/'brief/SHA256SUMS').read_text().splitlines():
        sha,k=line.split();assert digest(W/'brief'/k)==sha
    for k in ('f5.exe','input.json','pin.json'):
        p=COLD/k;assert digest(p)==digest(OLDH/'build/f8'/k)
        put(H/'build/f8'/k,p.read_bytes())
    assert digest(COLD/'f5.exe')==get(COLD/'pin.json')['sha']
    plan=get(OLDD/'BASE.json')
    for k,sha in plan['inputs'].items():assert digest(ROOT/k)==sha,k
    split=rows(OLDD/'SPLIT.csv')
    assert len({r['aliases'] for r in split})==len({r['source'] for r in split})==192
    p={r['donor']:r['group'] for r in split}
    ss={}
    for key in ['archive','dev','reserve7']:
        for r in get(Z/'domains.json')[key]:
            g=p[r['donor']]
            if g=='excluded' or r['occ']!=1:continue
            ss[r['id']]=dict(r,split=g)
    assert all(ss[k]==r for k,r in get(OLDH/'index.json').items())
    print(Counter((r['split'],r['cell'])for r in ss.values()))
    log(H/'index.json',ss)
    pin('S',dict(task=rev,pre='S',group='F10 DEV only, no formal holdout. Fixed and battle retain historical roles, excluded i125. No new blind evidence.',train='train, pilot subset by F10 BASE, first per cell, no outcomes. dev only tuning. labels may reuse train TREE10 and fresh Plan in separate heads.',fixed='first regular multi per hard fight, middle on odd hash, all available fixed donors. Fresh Plan after commitment. TREE10 sensitivity',battle='all F10 154 history regression only, plus first 16 per short cell hashed by id from same group',question='C before draw to first D/M. First two PlayCard actions or shorter prefix. No random barriers, no pending stops, no terminal or enemy replacement. Joint damage to front surviving enemy & absolute block, retain energy. Unknown distinct.',budget='AC, RAM 3.5GB, 75/72/70 GB decimal, no clock cap. Single-thread BLAS. Preserve FULL.',primary=['KB-KA fixed','Plan-Leaf[KB]-Plan whole'],seeds=[110,111,112],online=110),[H/'index.json',OLDD/'SPLIT.csv',OLDD/'BASE.json',COLD/'input.json',H/'build/f8/f5.exe',E/'lab11.py',*sorted((W/'brief').iterdir())])
def records(group):
    return sorted([r for r in read(H/'index.json').values()if r['split']==group],key=lambda r:sig(r['id']))
if __name__=='__main__':init()

