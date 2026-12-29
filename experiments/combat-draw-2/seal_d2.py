"""Local closure. Hash and CRC verification performs no build, replay or dataset writes."""
from labd import *
import io,msvcrt,stat,zipfile
TOP=OUT.parent
KEY='fb066430b4f9acc4a2d625036d33e97618bf8f60b6dee5555300d26de8c34db5'
INV=OUT/'inventory.gz'
END=OUT/'closed.json'
ZIP=TOP/'COMBAT-DRAW-2-HANDOFF.zip'
def entry(path):
    assert path.resolve()==path and not path.stat().st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT
    return dict(bytes=path.stat().st_size,sha256=digest(path))
def artifacts():
    return {p.relative_to(TOP).as_posix():entry(p)for d in (OUT,TOP/'jobs')for p in sorted(d.rglob('*'))if p.is_file()and p not in (INV,END)}
def light():
    return {p.relative_to(ROOT).as_posix():entry(p)for d in (DOC,HOME)for p in sorted(d.rglob('*'))if p.is_file()}
def handoff(files,init=False):
    prefix='COMBAT-DRAW-2/'
    sums=''.join(f"{meta['sha256']}  {name}\n"for name,meta in sorted(files.items()))
    if init and not ZIP.exists():
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED,compresslevel=8)as z:
            for name in files:z.writestr(prefix+name,(ROOT/name).read_bytes())
            z.writestr(prefix+'SHA256SUMS',sums)
        write(ZIP,b.getvalue())
    with zipfile.ZipFile(ZIP)as z:
        assert z.testzip()is None and len(z.namelist())==len(files)+1
        assert z.read(prefix+'SHA256SUMS').decode()==sums
        for k,m in files.items():assert sha(z.read(prefix+k))==m['sha256']
    return entry(ZIP)
def check():
    assert digest(OUT/'freeze.json')==digest(DOC/'FREEZE.json')==KEY
    assert digest(OUT/'review.json')==digest(DOC/'REVIEW.json')
    r=get('review.json');assert r['lock']==KEY
    assert r['tables']=={p.name:digest(p)for p in DOC.glob('*.csv')}
    assert r['source']==code()
    for k,v in get('freeze.json')['code'].items():assert r['source'][k]==v
    for k in ('REPORT','METHODS','PLAN'):assert (DOC/(k+'.md')).is_file()
    assert all(f['bytes']<2000000 for f in light().values())
def main(action):
    assert action in ('seal','verify')
    with (TOP/'lab.lock').open('r+b')as f:
        f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        try:
            check();files=light()
            if action=='seal':
                guard(True);verify()
                assert not git('diff','--cached','--name-only')and not git('diff','--name-only')
                assert not END.exists()and not INV.exists()
                packed=handoff(files,True);e=artifacts()
                write(INV,dict(light=files,heavy=e))
                write(END,dict(at=now(),branch=BRANCH,base=HEAD,plan=KEY,review=digest(OUT/'review.json'),
                    inventory=entry(INV),handoff=packed,light=len(files),items=len(e),bytes=sum(f['bytes']for f in e.values()),
                    scope='TREE-12 b7, DEV only, no promotion, frozen policies untouched',space=watch()))
            z=read(END)
            assert z['inventory']==entry(INV)and z['handoff']==handoff(files)
            assert z['plan']==KEY and z['review']==digest(OUT/'review.json')
            assert read(INV)==dict(light=files,heavy=artifacts())
            info('verified',digest(END),z)
        finally:
            f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
if __name__=='__main__':main(sys.argv[1])
