"""F13 local only. Start from this directory, python -B job13.py module method ..."""
import os,sys,subprocess,math,gzip,hashlib,shutil,time,json,io,orjson
from pathlib import Path
from collections import Counter,defaultdict
from contextlib import closing
E=Path(__file__).resolve().parent
R=E.parents[1];ROOT=R.parent; W=ROOT/E.name;D=ROOT/'combat-data-2'
H=ROOT/'sts2-assets/experiment-logs'/E.name/'first'
HEAD='084fcfe02a1083e6aedf48e1d8d109f72f796890'
PLAN='0f558838913dd252c6fd7273a96b48af1d0b2a224dea78db9ddf155f5d0c4780'
SEAL='a705c924f51a388f25e2ffcc9910ca96c5cd43d393ad52b2a3628aef4cd72f99'
CELLS=('1Elite','1Boss','2Elite','2Boss')
sys.path.append(str(E.with_name('combat-data-2')))
import contract2 as d2
from contract2 import digest,raw,read,sha,sig,private_bytes,stamp
GB=10**9
def guard(space=0):
    s=stamp()
    assert __debug__ and s['ac']==1 and s['ram']>3500000000 and s['commit']<.82,s
    assert s['free']>75*GB+space and not (W/'closed.json').exists(),s
    return s
def put(path,b):
    assert __debug__ and not (W/'closed.json').exists()
    assert any(home.resolve()==home and home in path.resolve().parents for home in (W,H))
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        if path.read_bytes()!=b:raise FileExistsError(path)
        return
    tmp=path.with_name(path.name+str(time.time_ns())+'.part')
    with tmp.open('xb')as fp:fp.write(b);fp.flush();os.fsync(fp.fileno())
    tmp.rename(path)
def save(path,data):
    buf=raw(data)
    put(path,gzip.compress(buf,compresslevel=2,mtime=0) if path.suffix=='.gz'else buf)
def freeze(name,**data):
    p=W/(name+'.json')
    assert not p.exists()
    save(p,dict(stamp=guard(5000000),name=name,head=HEAD,**data))
    print(p.name,digest(p),flush=True)
def code(*names):return {n:digest(E/n)for n in names}
def check(d):
    for n,h in d.items():assert digest(E/n)==h,n
def stage(name):return read(W/(name+'.json'))
def group(k):
    r=int(sig(['f13owner',k])[:10],16)%100
    return 'train' if r<85 else 'tune' if r<90 else 'report'
def cpu():return d2.cpu()
def git(*a):return subprocess.check_output(['git','-C',str(R),*a]).decode().strip()
