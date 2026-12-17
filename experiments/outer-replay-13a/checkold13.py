"""Fresh inventory walk. Never loads model runtimes, simulators or archived job entry points."""
from base13 import *
from concurrent.futures import ThreadPoolExecutor
def audit(n):
    files=manifest(n)
    assert all(sha(res(n)/f)==value for f,value in files.items())
    root=job(n)
    for f,v in read(root/'closed.json')['code'].items():assert sha(res(n).parent/f)==v
    expected=read(root/'inventory.json.gz')
    actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    assert actual==set(expected)|{'inventory.json.gz','closed.json'},(n,len(actual),len(expected))
    def test(name):
        path=root/name
        assert not path.lstat().st_file_attributes&1024
        assert [path.stat().st_size,sha(path)]==expected[name],name
    with ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(test,expected))
    print(n,len(expected),'matches',flush=True)
    return dict(files=len(expected),bytes=sum(v[0] for v in expected.values()),closed=OLD[n],results=len(files))
if __name__=='__main__':emit('old_integrity.json',{n:audit(n) for n in (10,11)})
