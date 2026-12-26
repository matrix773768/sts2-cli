"""COMBAT-MATH-2 isolate. Frozen parents supply pure generators and readers."""
import sys,os,io,platform
from pathlib import Path
H2=Path(__file__).resolve().parent
sys.path.insert(0,str(H2.parent/'combat-math-1'))
from real1 import *
from qa1 import case
import builder
Z2=L/'combat-math-2/run01'
D2=R/'docs/combat-math-2'
KIT2=KIT1.parent/'COMBAT-MATH-2'
sys.path.append(str(KIT2))
import math2
CELLS=math2.CELLS
ADD=[[],['ShrugItOff'],['Bloodletting'],['ShrugItOff','Bloodletting']]
BASE='b4e72aa173e3ae3bf02d8ec79363dd0f00df6ffe'
assert __debug__ and H2==R/'experiments/combat-math-2'
def safe(reserve=3e9):
    free=shutil.disk_usage(Z2).free
    assert not (Z2/'closed.json').exists() and free>=70e9+reserve and ram()[1]>3.8e9,(free,ram())
    return free
def save(path,value):
    p=Z2/path
    assert (Z2 in p.parents or D2 in p.parents)and p.resolve()==p
    safe();p.parent.mkdir(parents=True,exist_ok=True)
    data=value if type(value)==bytes else raw(value)
    if p.suffix=='.gz':data=gzip.compress(data,compresslevel=3,mtime=0)
    if p.exists():assert p.read_bytes()==data,p
    else:
        tmp=p.with_name(p.name+str(time.time_ns())+'.part')
        with tmp.open('xb')as f:f.write(data)
        tmp.rename(p)
    return sha(data)
def sheet2(path,rows):
    buf=io.StringIO();w=csv.DictWriter(buf,list(rows[0]),lineterminator='\n')
    w.writeheader();w.writerows(rows);return save(path,buf.getvalue().encode())
def src2():
    return {p.name:hashfile(p)for p in sorted(H2.iterdir())if p.suffix in ('.rs','.py')}
def opening2():
    assert hashfile(Z2/'open.json')==hashfile(D2/'INITIAL.json')
    return read(Z2/'open.json')
def locked():
    assert hashfile(Z2/'freeze.json')==hashfile(D2/'LOCK.json')
    z=read(Z2/'freeze.json');assert z['initial']==hashfile(Z2/'open.json')
    return z
def unlock():
    v=locked()
    for p,h in v['source_and_binary_sha256']['source'].items():assert hashfile(H2/p)==h,p
    for p,h in v['source_and_binary_sha256']['programs'].items():assert hashfile(Z2/p)==h,p
    return v
def domain(k):
    assert hashfile(Z2/'spaces.gz')==opening2()['domains_and_exclusions']['lists']
    return read(Z2/'spaces.gz')[k]
def req(s,i,j):
    x=case(s,i,ADD[j]);assert x['seed']==s*2048+i
    return x
def guarded(part):
    import access
    assert hashfile(access.RECEIPT)==opening2()['eligibility_receipts']['receipt']and not (DL/'lock.json').exists()
    return authorized(part)[-1]
def programs(tags):
    obj={}
    for tag in tags:
        root=Z2/'build'/tag
        meta=read(root/'meta.json')
        for p in ('math.exe','code.rs','meta.json'):
            d=hashfile(root/p);obj[f'build/{tag}/{p}']=d
            if p!='meta.json':assert d==meta['binary'if p.endswith('exe')else'src']
    return obj
def manifest(stage,files,**other):
    return save(f'{stage}/done.json',dict(files={str(p.relative_to(Z2)):hashfile(p)for p in files},at=now(),free=safe(),**other))
def verified(stage):
    d=read(Z2/stage/'done.json')
    for k,h in d['files'].items():assert hashfile(Z2/k)==h,k
    return d
def multi(script,jobs):
    return groupwork(str(H2/script),jobs)
