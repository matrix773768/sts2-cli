from pathlib import Path
import sys,os,subprocess,time,json,hashlib,zipfile,shutil,csv,orjson,gzip,statistics as st,collections,inspect,runpy
from contextlib import closing,ExitStack
X=Path(__file__).resolve().parent
Z=X.parent/'combat-frontier-3'
sys.path.insert(0,str(Z))
import lab3 as old
from lab3 import R,fac,ref,be,port,live,bind,digest,read,rows,now,free,save,get
sys.path.insert(0,str(X))
D=R/'docs'/X.name;W=R.parent/X.name
HOST=be.LOG/X.name/'run01'
BR=old.HOST/'build/bridge'
H='817b5c0f7ea5989408873a73703d43f77dd17285'
K=get(old.D/'MIGRATION-LOCK.json')['plan']['configs']['F']
def guard(start=False):
    z=be.watch()
    assert __debug__ and z['free']>(75 if start else 72)*10**9 and z['ac'] and z['ram']>4e9,z
    assert not any((p/k).exists()for p in (HOST,W)for k in ['closed.json','hold'])
    return z
def attach():
    bind(ref.verify,guard=guard)()
    bind(ref.setup,OUT=HOST,guard=guard)()
    live.binary=fac.live_bin
record=bind(old.record,guard=guard,D=D,W=W,HOST=HOST)
table=bind(old.table,D=D)
lock=bind(old.lock,record=record,X=X,D=D,H=H,guard=guard)
def dev():return old.roster('dev')
def regression():return get(old.D/'MIGRATION-LOCK.json')['plan']['rows']
def eligible():return [r for r in old.roster('history') if r['cell']!='2Normal']
def intake():
    guard(True)
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip()==H
    W.mkdir();HOST.mkdir(parents=True)
    cfg=bind(ref.verify,guard=guard)()
    assert cfg==get(old.D/'INTAKE.json')['plan']['cfg'] and be.roster()==be.get('roles.json')
    kit=Path.home()/'Downloads/COMBAT-FRONTIER-4.zip'
    assert digest(kit)=='f42ad3172738a72e641a3621ac5bdf4eee4ae94d03ab1e1d784af0634601de3c'
    with zipfile.ZipFile(kit)as f:
        for line in f.read('SHA256SUMS.txt').decode().splitlines():
            h,name=line.split();assert hashlib.sha256(f.read(name)).hexdigest()==h
        raw=f.read('frontier4_probe.py')
        assert hashlib.sha256(raw).hexdigest()=='2f7d1fc3a0c97bd46b1d6a51ff18d53fdfc45fc3ff8a07a73008adc9b6c39a31'
        toy=subprocess.check_output([sys.executable,'-I','-B','-'],input=raw,cwd=W)
    with zipfile.ZipFile(R.parent/'CombatLab25/COMBAT-FRONTIER-3-LIGHT.zip')as f:
        assert not f.testzip()
        for k in f.namelist():assert f.read(k)==(R/k).read_bytes()
    assert K==dict(bridge=True,cols=7,layers=3,scenes=2,wave=True)
    for name,h in get(BR/'input.json')['inputs'].items():
        if name.startswith('src/bin/'):assert digest(BR/Path(name).name)==h
    assert digest(BR/'planner.exe')==get(BR/'pin.json')['sha']
    a=dev();b=regression();c=eligible()
    assert [len(g)for g in (a,b,c)]==[47,72,88]
    for k in ('i','donor','prefix'):
        groups=[{r[k]for r in y}for y in (a,b,c)]
        assert len(set.union(*groups))==sum(map(len,groups))
    prev=rows(old.D/'PARTS.csv');active=[q for q in prev if q['m']=='F']
    times={k:sum(int(t[k])for t in active)/2e9 for k in ['decision','rules','other','allocation']}
    plan=dict(dev=a,diagnostic=[b[j] for j in [7,38,15,52,54,13,22,29,62]],reserved=c,terms=be.get('roles.json')['note'],
      base_config=K,asset=digest(kit),cfg=cfg,main='2026-12-31T11:44:14Z',example=toy.decode(),timing=times)
    lock('INTAKE',plan,[D/'START.md',old.D/'SHA256SUMS',old.D/'CLOSED.json',ref.ASSET,be.ten.OUT/'freeze.json',BR/'pin.json',BR/'input.json',BR/'planner.exe'])
    print(toy.decode(),times,guard(),collections.Counter(x['cell']for x in c))
if __name__=='__main__':intake()
