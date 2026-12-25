"""Read-only fresh NTFS scope. Inventory output outside the source and project Git."""
import sys, os
from pathlib import Path
Y=Path(__file__).resolve().parents[1]/'storage-2'
sys.path.insert(0,str(Y))
import observe as o
from observe import (root,REPO,Z,AS,log,now,free,disk,attrs,long,seal,get,sha,stream,walk,Counter,defaultdict,
                     ProcessPoolExecutor,as_completed,subprocess,gzip,orjson)
S=root/'storage-3'
N='combat-night-20261224'
H=REPO/'experiments'/N
D=REPO/'docs'/N
def ensure():
    assert __debug__ and subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO).strip().startswith(b'c4828298')
    o.guard(2_000_000_000)
    assert Path(os.getenv('STS2_ASSET_ROOT') or AS).resolve()==AS
    assert not AS.lstat().st_file_attributes&1024 and not log.lstat().st_file_attributes&1024
    assert S==AS.parent/'storage-3' and S.is_dir() and not S.lstat().st_file_attributes&1024
    assert sha(Z/'closed.json')==get(Y/'results/receipt.json')['closed']
def scope():
    def names():
        for p in sorted(AS.iterdir()):
            assert p.name in ('experiment-logs','engine-builds','trajectories','checkpoints','manifests','tactical-labels')
            if p==log:yield from (a for a in sorted(log.iterdir()) if a.name!=N)
            else:yield p
    return [[str(p.relative_to(root))] for p in names()]
def measure(args):
    assert args[0] in ('begin','end')
    o.Z=S
    return o.group(args)
def scan(tag):
    assert tag in ('begin','end')
    if tag=='begin' and not S.exists():S.mkdir()
    ensure()
    jobs=scope()
    doc=dict(disk=disk(),root=str(root),tasks=jobs,excludes=[str(log/N)],source=sha(Path(__file__)),reader=sha(Y/'observe.py'))
    if tag=='begin':seal(S/'scope.json',doc)
    else:assert doc==get(S/'scope.json')
    folder=S/tag;folder.mkdir()
    start=now();initial=free();samples=[];items=[]
    print(start,tag,len(jobs),initial,flush=True)
    with ProcessPoolExecutor(4) as pool:
        for f in as_completed([pool.submit(measure,(tag,i,j)) for i,j in enumerate(jobs)]):
            row=f.result();items.append(row)
            samples.append([now(),row['seq'],row['counts'][0],free()])
            if len(items)%60==0: print(now(),len(items),sum(x['counts'][0] for x in items),free(),flush=True)
    assert scope()==jobs
    errors=[e for b in items for e in b['errors']]
    seal(S/(tag+'.json'),dict(start=start,stop=now(),free=initial,after=free(),samples=samples,scope=sha(S/'scope.json'),errors=errors,groups=sorted(items,key=lambda a:a['seq'])))
    print('finished',tag,now(),len(items),sum(x['counts'][0] for x in items),sum(x['counts'][2] for x in items),free(),errors[:3])
def parts(tag):
    jobs=get(S/'scope.json')['tasks']
    meta=get(S/(tag+'.json'))
    assert len(jobs)==len(meta['groups']) and sha(S/'scope.json')==meta['scope']
    for i,v in enumerate(meta['groups']):
        p=S/tag/('%04d.gz'%i)
        assert i==v['seq'] and v['h']==sha(p)
        yield jobs[i][0].replace('\\','/'),p
def count(paths):
    unique={};a=0
    for x in paths:
        errors=[]
        for p in walk(long(x),errors) if x.is_dir() else [long(x)]:
            r=attrs(p)
            if tuple(r[:2]) not in unique:unique[tuple(r[:2])]=r[4];a+=r[4]
        assert not errors,errors[:1]
    return a
if __name__=='__main__':scan(sys.argv[1])
