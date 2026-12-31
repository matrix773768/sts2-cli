"""Close both private stores, then pack only the two lightweight versioned directories."""
from lab import *
import zipfile,ast
out=R.parent/'sts2-assets/experiment-logs/combat-frontier-2/run01'
def inventory(folder):
    p=folder/'evidence.sha256'
    if (folder/'closed.json').exists():
        assert read(folder/'closed.json')['inventory']==digest(p)
        return
    assert not p.exists()
    files=[f for f in sorted(folder.rglob('*')) if f.is_file()]
    assert all(not f.is_symlink()for f in files)
    p.write_text(''.join(f'{digest(x)}  {x.relative_to(folder).as_posix()}\n'for x in files),'utf8')
    assert len(p.read_text('utf8').splitlines())==len(files)
    dump(folder/'closed.json',dict(utc=now(),base=HEAD,inventory=digest(p),files=len(files),size=sum(x.stat().st_size for x in files),free=free()))
def close():
    assert not list((out/'score').glob('*.gz'))
    manifest={}
    for folder in (W,out):
        inventory(folder)
        manifest[folder.relative_to(R.parent).as_posix()]=read(folder/'closed.json')
    dump(D/'CLOSED.json',manifest)
    print(manifest)
def package():
    for folder in (W,out):
        assert read(folder/'closed.json')['inventory']==digest(folder/'evidence.sha256')
    index=D/'SHA256SUMS'
    for path in E.glob('*.py'):ast.parse(path.read_text('utf8'))
    files=[p for d in (E,D)for p in sorted(d.rglob('*'))if p.is_file()and p!=index]
    assert all((p.suffix in ('.rs','.py','.json','.md','.csv','.inc')or p.name=='.gitattributes')and p.stat().st_size<200000 for p in files)
    assert all((D/x).exists()for x in ['REPORT.md','REVIEW.md','CLOSED.json'])
    index.write_text(''.join(f'{digest(p)}  {p.relative_to(R).as_posix()}\n' for p in files),'utf8')
    archive=R.parent/'CombatLab25/COMBAT-FRONTIER-2-NIGHT-LIGHT.zip'
    assert not archive.exists()and not archive.with_suffix('.sha256').exists()
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9)as z:
        for p in files+[index]:z.write(p,p.relative_to(R).as_posix())
    with zipfile.ZipFile(archive)as z:
        assert z.testzip()==None and len(z.namelist())==len(files)+1
        for p in files+[index]:assert z.read(p.relative_to(R).as_posix())==p.read_bytes()
    archive.with_suffix('.sha256').write_text(digest(archive)+'  '+archive.name+'\n','ascii')
    print(now(),len(files)+1,archive,archive.stat().st_size,digest(archive),free())
if __name__=='__main__':
    if sys.argv[1]=='close':close()
    elif sys.argv[1]=='bundle':package()
