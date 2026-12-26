"""Scan a closed NTFS tree without following any reparse point. Each record
is obtained by streaming all bytes on each pass, including the validation pass."""
from opt import *
from stat import FILE_ATTRIBUTE_REPARSE_POINT
from concurrent.futures import ThreadPoolExecutor
import hashlib
def scan(root):
    with os.scandir(root)as entries:
        for d in entries:
            q=d.stat(follow_symlinks=False)
            assert not q.st_file_attributes & FILE_ATTRIBUTE_REPARSE_POINT
            if d.is_dir():yield from scan(d.path)
            else:
                assert d.is_file()
                yield os.path.relpath(d.path,J).replace('\\','/'),q.st_size,q.st_mtime_ns
def bytehash(name):
    h=hashlib.sha256()
    n=0
    with open(J/name,'rb')as r:
        while True:
            d=r.read(1048576)
            if not d:break
            h.update(d)
            n+=len(d)
    return n,h.hexdigest()
def stream(names,n=2):
    with ThreadPoolExecutor(n)as pool:
        for i in range(0,len(names),256):
            b=names[i:i+256]
            for nm,z in zip(b,pool.map(bytehash,b),strict=True):yield nm,z
def selection():
    assert J==J.resolve()
    rows={};cache=0
    for k,n,t in scan(J):
        if k.startswith(('build/target/','build/cargo-home/')) or '/work/' in k:cache+=n;continue
        assert k not in rows
        rows[k]=[n,t]
    return rows,cache
def pilot():
    a=time.monotonic()
    rows,c=selection()
    print(len(rows),c,time.monotonic()-a,now(),flush=True)
    r=random.Random(69)
    names=[k for k in rows if not k.endswith('.partial')]
    for t in [1,3]:
        sample=r.sample(names,3000)
        b=time.monotonic()
        size=0
        for k,(n,h) in stream(sample,t):
            assert rows[k][0]==n
            size+=n
        print(t,size,time.monotonic()-b,(time.monotonic()-b)*len(rows)/len(sample),now(),flush=True)
if __name__=='__main__':pilot()
