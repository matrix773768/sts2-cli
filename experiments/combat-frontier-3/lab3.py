"""Historical developer cohorts from Frontier 2. No protected or formal acceptance data."""
from pathlib import Path
import sys,os,subprocess,time,json,hashlib,zipfile,shutil,csv,orjson,gzip,statistics as st,collections
X=Path(__file__).resolve().parent
R=X.parents[1]; D=R/'docs'/X.name; W=R.parent/X.name
B=X.parent/'combat-frontier-2b'
sys.path.insert(1,str(B))
import facility as fac
from facility import ref,be,port,live,bind,digest,read,rows,now,free,save
sys.path.insert(0,str(X))
PREV=R/'docs'/B.name
H='7502a03e5ac67e576ba70d1cdd11bcf1063d6726'
P=fac.P; A=fac.A
HOST=be.LOG/X.name/'run01'
def guard(start=False):
    x=be.watch()
    assert __debug__ and x['free']>(75 if start else 72)*10**9 and x['ac'] and x['ram']>4e9,x
    assert all(not (d/b).exists()for d in (HOST,W)for b in ['closed.json','hold'])
    return x
def record(path,data):
    guard()
    assert any(d in path.resolve().parents for d in (W,HOST,D)),path
    path.parent.mkdir(parents=True,exist_ok=True)
    body=orjson.dumps(data,option=orjson.OPT_SORT_KEYS|orjson.OPT_SERIALIZE_NUMPY)
    with path.open('xb') as out: out.write(gzip.compress(body,compresslevel=4,mtime=0) if path.suffix=='.gz'else body+b'\n')
def get(path):
    return orjson.loads(gzip.decompress(path.read_bytes())if path.suffix=='.gz'else path.read_bytes())
def table(name,rows):
    p=D/(name+'.csv');assert not p.exists();save(p,list(rows))
def lock(tag,plan,extra=()):
    p=D/(tag+'.json')
    files=[f for f in X.iterdir()if f.is_file()]+list(extra)
    record(p,dict(utc=now(),base=H,resources=guard(True),plan=plan,
                  sha={f.relative_to(R.parent).as_posix():digest(f)for f in files}))
def binary(tag):
    assert tag=='confirm1'
    return fac.live_bin(tag)
def settings():
    return bind(ref.verify,guard=guard)()
def attach():
    settings()
    bind(ref.setup,OUT=HOST,guard=guard)()
    live.binary=binary
def roster(g):
    if g=='dev':return ref.select(47)
    if g=='history':return ref.roster('test')
    raise ValueError(g)
def intake():
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).strip().decode()==H
    guard(True); W.mkdir();HOST.mkdir(parents=True)
    kit=Path.home()/'Downloads/COMBAT-FRONTIER-3.zip'
    assert digest(kit)=='db49d082e4b2b9c30fa0e0e1a9b26663c3ea119d25ec0a65feb2ad9c849afdca'
    with zipfile.ZipFile(kit)as z:
        for line in z.read('SHA256SUMS.txt').decode().splitlines():
            h,k=line.split();assert hashlib.sha256(z.read(k)).hexdigest()==h
    with zipfile.ZipFile(R.parent/'CombatLab25/COMBAT-FRONTIER-2-NIGHT-EXTENSION-LIGHT.zip')as z:
        assert not z.testzip()
        for n in z.namelist():assert (R/n).read_bytes()==z.read(n)
    cfg=settings()
    assert be.roster()==be.get('roles.json')
    prev=fac.prior('intake.json')['groups']
    assert all(prev[k]==ref.roster(k) for k in ('dev','test'))
    a,b=[roster(g) for g in ('dev','history')]
    assert len(a)==47 and len(b)==105
    for k in ['donor','prefix','i']:assert not {r[k]for r in a}&{r[k]for r in b}
    plan=dict(time='2026-12-31T10:00:17Z',kit=digest(kit),cfg=cfg,dev=a,history=b,initial=12,
        history_usage='historically exposed. no new blind acceptance.',budget=[75,72,70])
    lock('INTAKE',plan,[D/'START.md',PREV/'SHA256SUMS',PREV/'CLOSED.json',ref.ASSET,be.ten.OUT/'freeze.json'])
    for i,r in enumerate(a[:12]):
        q=port.req(r);record(W/f'prefix/{i}.gz',q)
        print(i,r['cell'],r['i'],len(q['prefix']))
if __name__=='__main__':intake()
