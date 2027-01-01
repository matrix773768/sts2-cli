"""Local immutable data. Use python -B in experiments/combat-frontier-12."""
from pathlib import Path
import sys, os, zipfile
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
E=Path(__file__).resolve().parent
F11=E.with_name("combat-frontier-11")
sys.path.insert(1,str(F11))
import lab11 as old
from lab11 import (read,rows,guard,digest,sig,ROOT,R,CELLS,COLD,Z,orjson,Counter,
                    defaultdict,subprocess,time,closing,json,gzip,st,math,io,csv,hashlib)
A=old.W/'local-only'
W=ROOT/E.name
HEAD='711fbe89253c38ab85860e44e69e475e8fd67ead'
B=W/'brief'
def put(p,b):
    if not __debug__ or W not in p.resolve().parents or (W/'closed.json').exists():raise ValueError(p)
    p.parent.mkdir(exist_ok=True,parents=True)
    if p.exists():
        if p.read_bytes()!=b:raise FileExistsError(p)
        return
    with p.open('xb') as fp:fp.write(b)
def save(p,x):
    b=orjson.dumps(x,option=orjson.OPT_SERIALIZE_NUMPY|orjson.OPT_NON_STR_KEYS)
    put(p,gzip.compress(b,compresslevel=2,mtime=0) if p.suffix=='.gz' else b)
def lock(k,x):
    dest=W/(k+'.json')
    assert not dest.exists()
    save(dest,dict(stamp=guard(),head=HEAD,gatebook_sha256=digest(B/'gatebook.json'),**x))
    print(k,digest(dest))
def check_split():
    split=rows(A/'SPLIT.csv')
    assert split==rows(old.OLDD/'SPLIT.csv')
    reg=Z.parents[1]/'combat-tree-8-night/run01/registry.json'
    assert digest(reg)=='89131a950727a45fc77ef88f29ea72ad75a6f69f73fb4f06ff797a0df2ab2e78'
    book=read(reg)
    assert book['use'].startswith('dev unrestricted research')
    donors=book['worlds']['dev']
    for k in ['donor','source','aliases','i']:assert len({x[k] for x in split})==len(split)==192
    assert len({str(v) for d in donors for v in d.values()})==768
    pool=read(Z/'domains.json')
    eligible={}
    for r in split:assert sig(sorted(map(str,donors[int(r['i'])].values())))==r['aliases']
    for k in ('archive','dev','reserve7'):
        for x in pool[k]:
            r=split[x['i']]
            assert (r['source'],r['donor'])==(x['prefix'],x['donor'])
            if x['occ']==1 and r['group']!='excluded':eligible[x['id']]=dict(x,split=r['group'])
    assert eligible==read(old.H/'index.json')
    assert all(eligible[k]==v for k,v in read(old.OLDH/'index.json').items())
    return dict(count=Counter(d['group'] for d in split),n=Counter(d['split'] for d in eligible.values()),
                registry=digest(reg),aliases=768,split=digest(A/'SPLIT.csv'),pool=digest(old.H/'index.json'))
def start():
    assert old.branch()=='research/m1-rep-9d2a'
    git=lambda *a:subprocess.check_output(['git',*a],cwd=R).decode().strip()
    assert git('rev-parse','HEAD')==HEAD
    src=Path.home()/'Downloads/COMBAT-FRONTIER-12.zip'
    assert digest(src)=='14ec0ea5c43ae1f47f7ee62caf6337b5b359c2130abd469e8c719a773d50a805'
    with zipfile.ZipFile(src) as z:
        for n in z.namelist():put(B/n,z.read(n))
    for s in (B/'SHA256SUMS').read_text().splitlines():
        h,n=s.split();assert h==digest(B/n)
    s=check_split()
    print(s,guard())
    lock('start',dict(split=s,git=git('status','--short'),archive=digest(old.W/'closed.json'),
        package=digest(src),files={f.relative_to(B).as_posix():digest(f) for f in B.rglob('*') if f.is_file()},
        eligibility='F10/F11 historical DEV groups only, first occurrence. Exclude i125. Frozen fixed and fight panels regression only. Separate TREE10 labels. No online W or privileged future.',
        sampling='All natural Plan N, entire eligible archives separately. Dedup public board per family. Mechanism supplementation by legal branches before outcomes, separate denominator. Hash ordering by battle and root. Transfer held queries Q1 damage=13, Q1 triple (8,4,1), no tuning; training/external fits exclude. First eight fixed roots by frozen index for extra32.',
        baseline='first two per hard cell by F11 order, KB110, Plan. FP32 0.0002 HP. Exact tape/settlement.',
        budget='AC only, 3.5GB free RAM, 75/72/70 decimal GB, no deadline. Single thread BLAS.',
        seed=12031,price='disjoint F12 streams, equal conditions, never filter fixed/fights by outcome',
        target='C=preDraw. Native settlement HP after Plan, death zero, historical DEV only. Four-cell donor bootstrap. No promotion.'))
def inventory():
    a=rows(A/'LEARNING.csv')
    names={r['key']:r for r in a}
    items={}
    for k in ('LEARNING','KNOWLEDGE','WITNESS','PROCESS','MOMENT_SCORES','EVIDENCE_SCORES','FIX_PRICES','FIX_GATES','SWING'):
        f=A/(k+'.csv');v=rows(f)
        items[k]=[len(v),digest(f),list(v[0])]
    runs={}
    for f in (old.H/'models').glob('*.json'):
        v=read(f);assert v['sha']==digest(f.with_suffix('.pt'))==names[f.stem]['sha']
        runs[f.stem]=[v['steps'],v['chosen'],v['metrics']['plan'],v['metrics']['pair'],v['seconds']]
    assert set(runs)==set(names)
    print(len(runs),[k for k in runs if 'main' not in k],{k:v[0]for k,v in items.items()})
    save(W/'history.json',dict(runs=runs,tables=items,unsupported=['noZ','td'],code=digest(F11/'fit11.py')))
if __name__=='__main__':start();inventory()
