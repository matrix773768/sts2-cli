"""Read-only validation of an asset closure and the associated checkout."""
from pathlib import Path
import gzip,hashlib,json,sys,zipfile
here=Path(__file__).resolve().parent
w=next(x for x in here.parents if (x/'sts2-rep').is_dir())
sys.path.insert(0,str(w/'sts2-rep/tools'))
from research_assets import verify,sha
def check(repo,name):
    docs=repo/'docs'/name
    manifest=json.loads((repo/'experiments'/name/'manifest.json').read_bytes())
    seal=json.loads(verify(manifest['files']['seal']).read_bytes())
    assert seal['scope']=='development only'and seal['acceptance']=='paused'
    assert seal['index']==manifest['files']['index']
    count=total=0;seen=set()
    with gzip.open(verify(seal['index']),'rt',encoding='utf-8')as f:
        for line in f:
            r=json.loads(line);p=verify(r)
            assert p not in seen;seen.add(p)
            count+=1;total+=r['size']
    assert count==manifest['files_count']==seal['files']
    assert total==seal['protected']+seal['rebuildable']
    for k,h in seal['light'].items():assert sha(repo/k)==h,k
    hashes=docs/'SHA256SUMS.txt'
    paths={hashes}
    for line in hashes.read_text('utf8').splitlines():
        h,path=line.split('  ',1)
        p=repo/path
        assert p not in paths and sha(p)==h,p
        paths.add(p)
    target=w/'CombatLab25'/(name.upper()+'-dev-results.zip')
    if target.is_file():
        assert sha(target)==target.with_suffix('.zip.sha256').read_text('utf-8').split()[0]
        with zipfile.ZipFile(target)as z:
            assert len(z.namelist())==len(paths)
            for p in paths:assert z.read(p.relative_to(repo).as_posix())==p.read_bytes()
    print(name,'raw',count,total,'verified light files',len(paths),'local zip',target.is_file())
if __name__=='__main__':check(Path(sys.argv[1]).resolve(),sys.argv[2])
