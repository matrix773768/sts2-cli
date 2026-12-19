"""NTFS inventory. Only the sealed RP5 project list and explicit project additions."""
from pathlib import Path
import os,sys,hashlib
REPO=Path(__file__).resolve().parents[2]
ROOT=REPO.parent
Z=ROOT/'storage-2'
OLD=ROOT/'storage-1'
PRIOR=ROOT/'storage-1a'
for k,h in [('base.py','e1f498700aee2e003a391ca4eb7d6f9e9517776ae1cfdb8b119cc291f3aeaf78'),('win.py','894d5500b30c53d7e82d8e5d94960b77af8f6395751744485495c77e169054c0')]:
    assert hashlib.sha256((OLD/k).read_bytes()).hexdigest()==h
sys.path.insert(0,str(OLD))
from base import *
from concurrent.futures import ProcessPoolExecutor,as_completed
AS=root/'sts2-assets'
HERE=REPO/'experiments/storage-2'
L=HERE/'results'
HEAD='b78df02ef010e3833d5c78efbff908a52a08d0f4'
def guard(need=0):
    assert __debug__ and free()>80_000_000_000+need
    assert root==ROOT and disk()==dict(serial='6602bf33',fs='NTFS',flags=65482495,block_clone=False)
def group(data):
    tag,i,g=data
    target=Z/tag/f'{i:04}.gz';tmp=target.with_suffix('.tmp')
    errors=[];count=[0,0,0];prefix=long(root)+'\\'
    with gzip.open(tmp,'xb',compresslevel=1) as f:
        for a in g:
            cur=prefix+a
            try:
                md=os.lstat(cur)
                if md.st_file_attributes&1024:errors.append([cur,'reparse']);continue
            except OSError as e:errors.append([cur,str(e)]);continue
            for path in walk(cur,errors) if md.st_file_attributes&16 else [cur]:
                try:v=attrs(path)
                except OSError as e:errors.append([path,str(e)]);continue
                f.write(orjson.dumps([path[len(prefix):].replace('\\','/'),*v[:-1]])+b'\n')
                count[0]+=1;count[1]+=v[3];count[2]+=v[4]
                if count[0]%50000==0:guard()
    tmp.rename(target)
    return dict(seq=i,counts=count,errors=errors,h=sha(target))
def scope():
    p=S.parent/'inventory/scope.json'
    assert sha(p)=='95242ecf62ca7d40e970a24e19d74a8ee6e90aa6f4a8dc523f63f4854575d0c7'
    x=get(p)
    assert x['volume']==disk() and x['root']==str(root) and Path(os.getenv('STS2_ASSET_ROOT') or AS).resolve()==AS
    extra=['storage-1','storage-1a','combat-self-improve-1-handoff','REPLAY14-errata-fe214ab3',
        'combat-explore-1-handoff-09a0e11b','outer-diversity-1-handoff-63e9a33','combat-order-1-handoff-7404114b']
    roots=sorted(x['roots']+extra);files=sorted(x['files'])
    assert len(roots)==106 and len(files)==517 and not set(roots)&set(files)
    assert {t.name for t in root.iterdir()}==set(roots+files+['storage-2'])
    seal(Z/'scope.json',dict(roots=roots,files=files,source=sha(p),disk=disk(),excluded=['storage-2']))
    return roots,files
def scan(tag):
    guard();assert tag in ['begin','end']
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()==HEAD
    roots,files=scope()
    tasks=[];start=now();space=free()
    def add(p):
        assert not p.lstat().st_file_attributes&1024
        for a in sorted(p.iterdir()):
            if a in [log,root/'sts2-cli/logs',root/'sts2-infra/logs']:add(a)
            else:tasks.append([str(a.relative_to(root))])
    for name in roots:
        if name in ('sts2-assets','sts2-cli','sts2-infra'):add(root/name)
        else:tasks.append([name])
    tasks.append(files)
    dest=Z/tag;dest.mkdir()
    print(now(),tag,len(tasks),free(),flush=True)
    pieces=[];samples=[]
    with ProcessPoolExecutor(5) as pool:
        for t in as_completed([pool.submit(group,(tag,i,g)) for i,g in enumerate(tasks)]):
            pieces.append(t.result())
            if len(pieces)%100==0 or len(pieces)==len(tasks):
                samples.append([now(),len(pieces),sum(r['counts'][0] for r in pieces),free()])
                print(samples[-1],flush=True)
    seal(Z/(tag+'.json'),dict(at=start,stop=now(),free=space,after=free(),samples=samples,scope=sha(Z/'scope.json'),
       tasks=tasks,groups=sorted(pieces,key=lambda t:t['seq']),errors=[e for t in pieces for e in t['errors']]))
def lines(tag):
    for r in get(Z/(tag+'.json'))['groups']:
        p=Z/tag/('%04d.gz'%r['seq']);assert sha(p)==r['h']
        yield from stream(p)
if __name__=='__main__':scan(sys.argv[1])
