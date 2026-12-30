"""Seal just the two research subtrees and the separate local raw-evidence set."""
from matrix import *
import zipfile, re, ast
def make(path,contents):
    with zipfile.ZipFile(path,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=5)as f:
        for p,name in contents:f.write(p,name)
    with zipfile.ZipFile(path)as f:
        assert not f.testzip()
        assert len(f.namelist())==len(contents)
        for p,name in contents:assert hashlib.sha256(f.read(name)).hexdigest()==sha(p)
    path.with_suffix('.sha256').write_bytes((sha(path)+'  '+path.name+'\n').encode())
    print(path,path.stat().st_size,sha(path))
def seal():
    import verify
    verify.audit()
    for p in E.glob('*.py'):ast.parse(p.read_text('utf8'))
    for p in D.glob('*.md'):
        for link in re.findall(r'\]\(([^)]+)\)',p.read_text('utf8')):
            assert (D/link).is_file(),link
    raw=W/'evidence.zip';light=R.parent/'CombatLab25/COMBAT-FRONTIER-1-LIGHT.zip'
    assert not raw.exists()and not light.exists()
    entries=[(p,p.relative_to(W).as_posix())for p in sorted(W.rglob('*'))if p.is_file()and p.suffix!='.exe']
    make(raw,entries)
    dump(D/'SEAL.json',dict(base=read(D/'LOCK.json')['base'],raw='combat-frontier-1/evidence.zip',digest=sha(raw),raw_size=raw.stat().st_size,free=shutil.disk_usage(W).free,light=light.name))
    sums=D/'SHA256SUMS'
    files=[(p,p.relative_to(R).as_posix())for home in [E,D]for p in sorted(home.iterdir())if p.is_file()and p!=sums]
    sums.write_bytes(''.join(sha(p)+'  '+n+'\n'for p,n in files).encode())
    make(light,files+[(sums,sums.relative_to(R).as_posix())])
if __name__=='__main__':seal()
