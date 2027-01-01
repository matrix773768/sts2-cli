"""Separate content-addressed custody over code and local experiment assets. No prose reports."""
from lab12 import *
import platform
HOME=old.H.parents[1]/'combat-frontier-12'/'first'
def items():
    for root in (E,W,HOME):
        for path in sorted(root.rglob('*')):
            if path in (W/'ledger.gz',W/'closed.json')or '__pycache__'in path.parts:continue
            if path.is_file():yield path.relative_to(ROOT).as_posix(),path
def track():
    def git(*args):return subprocess.check_output(['git',*args],cwd=R)
    assert old.branch()=='research/m1-rep-9d2a'and git('rev-parse','HEAD').decode().strip()==HEAD
    changes=git('diff','--cached','--name-only','-z').decode().split(chr(0))[:-1]
    expected=sorted(p.relative_to(R).as_posix() for p in E.iterdir()if p.is_file())
    assert sorted(changes)==expected
    assert all(Path(p).suffix in ['.py','.rs']or p.endswith('/.gitattributes')for p in expected)
    git('diff','--cached','--check')
    hashes={}
    for p in expected:
        blob=git('show',':'+p)
        h=hashlib.sha256(blob).hexdigest()
        assert h==digest(R/p),p
        hashes[p]=h
    print('code and tests only',len(hashes))
    return dict(index=hashes,status=git('status','--short').decode(),bytes=sum((R/k).stat().st_size for k in expected))
def check():
    receipt=read(W/'closed.json')
    assert receipt['sha256']==digest(W/'ledger.gz')
    manifest=read(W/'ledger.gz')
    assert len(manifest)==receipt['files']and sum(v[0]for v in manifest.values())==receipt['bytes']
    assert receipt['historical']==digest(old.W/'closed.json')==read(W/'start.json')['archive']
    assert receipt['base']==HEAD
    for i,(n,p) in enumerate(items()):
        assert manifest.pop(n)==[p.stat().st_size,digest(p)],n
        if i%4000==0:print('checked',i,flush=True)
    assert not manifest,list(manifest)[:2]
    print('hashes verified',receipt)
def verify():
    check()
    subprocess.run([sys.executable,'-B',B/'checks/verify12.py','--check',W],check=True)
def seal():
    assert not (W/'closed.json').exists()
    guard(False)
    snap=track()
    assert read(W/'review/git.json')==snap
    subprocess.run([sys.executable,'-B',B/'checks/verify12.py','--check',W],check=True)
    files={}
    for i,(n,p) in enumerate(items()):
        files[n]=[p.stat().st_size,digest(p)]
        if i%4000==0:print(i,flush=True);guard(False)
    save(W/'ledger.gz',files)
    for n,p in items():assert files[n]==[p.stat().st_size,digest(p)]
    save(W/'closed.json',dict(base=HEAD,historical=digest(old.W/'closed.json'),stamp=guard(False),
        files=len(files),bytes=sum(x[0]for x in files.values()),sha256=digest(W/'ledger.gz'),gatebook=digest(B/'gatebook.json'),
        inputs={k:digest(W/(k+'.json'))for k in ('start','training','confirmed','choices','lock','receipt')},
        boundary='F12 v1.0 DEV regression only. No promotion. Local machine evidence.'))
    print(read(W/'closed.json'))
def gitproof():save(W/'review/git.json',track())
if __name__=='__main__':globals()[sys.argv[1]]()
