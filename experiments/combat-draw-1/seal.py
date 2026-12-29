"""Seal only the DRAW files. Verification works without starting a policy."""
from lab import *
import stat,msvcrt,io
from contextlib import contextmanager
TOP=OUT.parent
SEAL=OUT/'closed.json'
INV=OUT/'inventory.gz'
ZIP=TOP/'COMBAT-DRAW-1-HANDOFF.zip'
LOCK='0f71eee9a1db29ab0918ace987012476a17efcc0cf537eff2fd6fdb5c46677c6'
REVIEW='772e0c865aad1b0c5e32ecf172027257468d425380f08e6cb7b7ba7512789481'
def index(p):
    assert p.resolve()==p and not p.stat().st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT,p
    return dict(bytes=p.stat().st_size,sha256=digest(p))
def light():
    return {p.relative_to(ROOT).as_posix():index(p)for d in (HOME,DOC)for p in sorted(d.iterdir())if p.is_file()}
def evidence():
    return {p.relative_to(TOP).as_posix():index(p)for d in (OUT,TOP/'jobs')for p in sorted(d.rglob('*'))
        if p.is_file()and p not in (INV,SEAL)}
@contextmanager
def exclusive():
    with (TOP/'lab.lock').open('r+b')as f:
        f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        try:yield
        finally:f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
def archive(files):
    prefix='COMBAT-DRAW-1/'
    sums=''.join(v['sha256']+'  '+k+'\n'for k,v in sorted(files.items()))
    if not ZIP.exists():
        assert not SEAL.exists()
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED,compresslevel=8)as z:
            for name in files:z.writestr(prefix+name,(ROOT/name).read_bytes())
            z.writestr(prefix+'SHA256SUMS',sums)
        write(ZIP,buf.getvalue())
    with zipfile.ZipFile(ZIP)as z:
        assert z.testzip()is None and len(z.namelist())==len(files)+1
        assert z.read(prefix+'SHA256SUMS').decode()==sums
        for k,v in files.items():assert sha(z.read(prefix+k))==v['sha256']
    return index(ZIP)
def check():
    assert digest(OUT/'freeze.json')==digest(DOC/'FREEZE.json')==LOCK
    assert digest(OUT/'review.json')==digest(DOC/'REVIEW.json')==REVIEW
    v=get('review.json');assert v['lock']==LOCK
    assert v['tables']=={p.name:digest(p)for p in DOC.glob('*.csv')}
    for k,h in v['source'].items():assert digest(HOME/k)==h
    for k in ('REPORT','METHOD','CASES','AUDIT','REPRODUCE'):assert (DOC/(k+'.md')).stat().st_size>600
    assert all(not read(p)['active']for p in (TOP/'jobs').glob('*.json'))
    assert not (OUT/'hold').exists()
    for tag in ('next','price','survey','first','obs','overlap'):
        build=OUT/'bin'/tag
        pin=read(build/'pin.json')
        for k,h in pin['source'].items():assert digest(build/k)==h
        assert digest(build/'tree9.exe')==pin['exe']
def main(action):
    with exclusive():
        check();files=light()
        if action=='seal':
            guard();verify();assert not SEAL.exists()
            assert get('start.json')['a4']==check_bin(A4,'a4')and get('start.json')['b7']==check_bin(B7,'b7')
            assert not git('diff','--cached','--name-only')
            assert not git('diff','--name-only')
            archive(files)
            items=evidence()
            write(INV,dict(heavy=items,light=files))
            write(SEAL,dict(at=now(),branch=BRANCH,base=HEAD,plan=LOCK,review=REVIEW,inventory=index(INV),
                handoff=archive(files),light=len(files),items=len(items),bytes=sum(t['bytes']for t in items.values()),
                scope='L+ exploratory. No selection for production. No transfer to TREE-12.',space=watch()))
        assert action in ('verify','seal')
        seal=read(SEAL)
        assert seal['inventory']==index(INV) and seal['handoff']==archive(files)
        assert read(INV)==dict(heavy=evidence(),light=files)
        assert seal['plan']==LOCK and seal['review']==REVIEW
        info('verified',digest(SEAL),seal)
if __name__=='__main__':main(sys.argv[1])
