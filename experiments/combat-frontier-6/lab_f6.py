"""F6 management. Separate namespaces for campaign, compatibility, and blind controls."""
import os,sys,time,hashlib,csv,json,io,subprocess,zipfile,gzip,shutil,orjson,statistics as st
from pathlib import Path
from collections import Counter,defaultdict
from contextlib import closing,ExitStack
from time import perf_counter_ns as tick
X=Path(__file__).resolve().parent
F=X.parent/'combat-frontier-5'
assert not os.environ.get('F5_REPLAY')
sys.path.insert(0,str(F))
import hub5 as old
from hub5 import R,A,L,get,record,guard,digest,sig,encode,pv,port,prev,be,now,bind,PC,setup,select,CELLS
import host5,contrast_f5 as compare
sys.path.insert(0,str(X))
ROOT=old.ARCH
LIB=old.ASSETS
FD=old.D
BASE='57f63fa008e7192604845b871e8159718ad48b3d'
D=old.D=R/'docs'/X.name
RAW=R.parent/X.name
SEA=L/X.name/'run01'
suffix=os.environ.get('F6_SPACE','')
assert not suffix or suffix.isidentifier()and len(suffix)<20
HOST=old.HOST=host5.HOST=SEA if not suffix else SEA.parent/suffix
W=old.W=host5.W=RAW if not suffix else R.parent/(X.name+'-'+suffix)
host5.ASSETS=SEA
def table(label,rows):
    assert not suffix
    old.table(label,rows)
def lock(label,plan,extras=()):
    assert not suffix
    paths=[p for p in X.iterdir()if p.is_file()]+list(extras)
    record(D/(label+'.json'),dict(base=BASE,time=now(),power=guard(True),plan=plan,
           files={p.relative_to(R.parent).as_posix():digest(p)for p in paths}))
def roster():return [r for k in 'teh' for r in select(k)]
def five():return get(FD/'FROZEN.json')['plan']['ids']
def identify(key):return next(x for x in roster()if x['id']==key)
def verified(r,probe):
    assert r in roster()
    return bind(old.prefix,historical=lambda:select('e'))(r,probe)
def pack(name,cases):
    archive=[]
    for r in cases:
        assert r in roster()
        file=L/f"combat-tree-8-night/run01/p2/dev/{r['i']:04}.gz"
        assert digest(file)==r['prefix']
        b=pv.slim(pv.get(f"p2/dev/{r['i']:04}.gz")['world'],r['j'])
        assert str(b['act'])+b['room']==r['cell']
        archive.append((r,b))
    record(HOST/(name+'.gz'),archive)
def init():
    assert not W.exists()and not HOST.exists()
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip()==BASE
    kit=Path.home()/'Downloads/COMBAT-FRONTIER-6-draft.zip'
    assert digest(kit)=='5b7a7fa3ec26e541b2cff0b9c1504a19fd3e28080885f170719856a9cdd3aaeb'
    with zipfile.ZipFile(kit)as z:
        for row in z.read('SHA256SUMS').decode().splitlines():
            h,k=row.split();assert hashlib.sha256(z.read(k)).hexdigest()==h
        coords=list(csv.DictReader(io.StringIO(z.read('F6-ROOTS.csv').decode('utf-8-sig'))))
    dec=list(csv.DictReader((FD/'DECISIONS.csv').open(encoding='utf-8-sig')))
    assert len(coords)==290 and all([u['id'],u['j'],u['legal_count'],u['complete_paths'],u['transitions']]==
        [v['id'],v['j'],v['menu'],v['options'],v['bound']]for u,v in zip(coords,dec,strict=True))
    assert be.r1.rolebook_r()==be.r1.get('roles.json')
    guard(True);W.mkdir();HOST.mkdir(parents=True)
    record(W/'inputs.json',dict(time=now(),start='2026-12-31T15:07:01Z',base=BASE,power=guard(),kit=digest(kit),counts=Counter(r['group']for r in coords),
        terms=be.r1.get('roles.json')['terms'],f5=digest(FD/'CLOSED.json'),config=PC,bindings=get(LIB/'deps.json')['weights']))
    pack('pilot',old.pilot())
    pack('compat',five())
    ids=['w1481Normal','w1482Boss','w0642Elite','w1721Boss','w0912Boss','w1412Boss','w1401Boss','w1481Elite','w1792Boss','w1902Weak']
    pack('dev',[identify(k)for k in ids]+old.historical())
    before=Counter(r['cell']for r in fresh());print(before,guard())
    rows=[]
    for id,j in [('w0642Elite',0),('w1792Boss',8),('w1792Boss',15)]:
        x=get(ROOT/f'paired/r/{id}.gz')['result']
        b=next(r for r in x['result']['b_receipts']if r['step']==j)
        l=next(r for r in x['world']['search_log']if r['step']==j)
        a,b0=l['co']['local'][:2];n=l['count']
        assert a>=n and b0>=n and b['chosen']==a-n and l['chance_override']==b0-n
        values=l['scores'];rows.append([id,j,b['quote'],a-n,values[a-n],b0-n,values[b0-n]])
    rows.append(['synthetic',0,10,0,11.25,1,10.875])
    table('B_GATE',[dict(id=i,j=j,base=v,nominee=p,pre=a,submitted=q,post=b,preGap=a-v,postGap=b-v,legacy=a-v>1,late=b-v>1)for i,j,v,p,a,q,b in rows])
def fresh():
    blocked={x['donor']for x in old.dev()+five()+old.historical()}
    return sorted([r for k in 'he'for r in select(k)if r['donor']not in blocked],key=lambda r:(CELLS.index(r['cell']),sig(['F6-protocol1',r['id']])))
if __name__=='__main__':init()
