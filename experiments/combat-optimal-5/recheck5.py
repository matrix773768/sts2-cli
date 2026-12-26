"""Verify the complete inventory from the final seal. Does not read early
digests. Check the volume and reject links/junctions before opening any file."""
from pathlib import Path
import os,json,gzip,sys,time,hashlib,stat,zipfile
from concurrent.futures import ThreadPoolExecutor
HOME=Path(__file__).resolve().parent
REPO=HOME.parents[1]
sys.path.insert(0,str(REPO/'tools'))
import research_assets as mgr
def listing(path):
    with os.scandir(path)as rows:
        for r in rows:
            st=r.stat(follow_symlinks=False)
            assert not st.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT
            if r.is_dir():yield from listing(r.path)
            else:yield r.path,st.st_size
def digest(name):
    h=hashlib.sha256()
    with open(name,'rb')as stream:
        for block in iter(lambda:stream.read(262144),b''):h.update(block)
    return h.hexdigest()
def audit(n):
    start=time.monotonic()
    m=json.loads((HOME/'manifest.json').read_bytes())
    assert m['experiment']=='combat-optimal-5'and m['root']=='experiment-logs/combat-optimal-5/run01'
    seal=json.loads(mgr.verify(m['files']['seal']).read_bytes())
    assert seal['index']==m['files']['index']
    root=mgr.resolve(m['root']);assert root==mgr.ROOT/m['root']
    files={};size=0;cache=0
    for path,sz in listing(root):
        size+=sz
        name=path[len(str(root))+1:].replace('\\','/')
        if name.startswith(('build/target/','build/cargo-home/'))or '/work/'in name:
            cache+=sz;continue
        if name in ['assets.jsonl.gz','closed.json']:continue
        assert name not in files and '..'not in name.split('/')
        files[name]=(path,sz)
    assert size==m['total_bytes']and cache==seal['private_cache']==m['cache']
    expected={};sums=dict(protected=0,rebuild=0)
    with gzip.open(mgr.verify(seal['index']),'rb')as src:
        for line in src:
            row=json.loads(line);key=row['path'];prefix=m['root']+'/'
            assert key.startswith(prefix)
            p,z=files.pop(key[len(prefix):])
            assert p not in expected and z==row['size']
            sums[row['role']]+=z
            expected[p]=row['sha256']
    assert not files and len(expected)==m['files_count']==seal['files']
    assert sums['protected']==m['protected']==seal['protected'] and sums['rebuild']==m['rebuildable']==seal['rebuildable']
    names=sorted(expected,reverse=True)
    print('independent',len(names),'files',size,'bytes',flush=True)
    with ThreadPoolExecutor(n)as jobs:
        for i in range(0,len(names),256):
            batch=names[i:i+256]
            for path,h in zip(batch,jobs.map(digest,batch),strict=True):assert h==expected[path],path
            if i%25600==0:print(i,round(time.monotonic()-start,1),time.strftime('%H:%M:%S'),flush=True)
    for k,h in seal['light'].items():assert digest(REPO/k)==h,k
    signed=REPO/'docs'/m['experiment']/'SHA256SUMS.txt'
    docs={signed.relative_to(REPO).as_posix():digest(signed)}
    for entry in signed.read_text('utf8').splitlines():
        h,k=entry.split('  ',1);assert k not in docs and digest(REPO/k)==h,k
        docs[k]=h
    assert set(docs)=={p.relative_to(REPO).as_posix()for folder in (HOME,signed.parent)for p in folder.rglob('*')if p.is_file()}
    package=REPO.parent/'CombatLab25/COMBAT-OPTIMAL-5-results.zip'
    if package.is_file():
        assert digest(package)==package.with_suffix('.zip.sha256').read_text('utf8').split()[0]
        with zipfile.ZipFile(package)as z:
            assert sorted(z.namelist())==sorted(docs)and z.testzip()is None
            for k,h in docs.items():assert hashlib.sha256(z.read(k)).hexdigest()==h
        print(package,digest(package),package.stat().st_size)
    print('verified',len(names),sums,len(docs),round(time.monotonic()-start,2),time.strftime('%Y-%m-%d %H:%M:%S'),flush=True)
if __name__=='__main__':audit(int(sys.argv[1]))
