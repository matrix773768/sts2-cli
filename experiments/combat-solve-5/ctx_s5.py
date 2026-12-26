from pathlib import Path
import sys
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'combat-solve-4'))
from freeze4s import *
from guard_s5 import gate,root as Z
from survey_ss import auth,allow
H=Path(__file__).resolve().parent
D=R/'docs/combat-solve-5'
KIT=KIT4s.parent/'COMBAT-SOLVE-5'
BASE='cffee347b05d660745f2136bb88a4c8e8e253e3a'
BINARY='3360addc838ae62a8e2bb281dff6d648406f4c22c759a74cba5a387abb2ea440'
CONFIG=[4,3,1400,12000,34000,16,36]
assert Z==L/'combat-solve-5/run01' and __debug__
def save(name,obj):
    p=Z/name
    assert p.resolve()==p and (Z in p.parents or D in p.parents) and not (Z/'closed.json').exists()
    data=obj if type(obj)==bytes else raw(obj)
    if p.suffix=='.gz':data=gzip.compress(data,compresslevel=3,mtime=0)
    if p.exists():assert p.read_bytes()==data,p
    else:
        p.parent.mkdir(parents=True,exist_ok=True)
        tmp=p.with_name(p.name+str(time.time_ns())+'.part')
        with tmp.open('xb')as f:f.write(data)
        gate();tmp.rename(p)
    return sha(data)
def csv5(p,rows):
    buf=io.StringIO();w=csv.DictWriter(buf,list(rows[0]),lineterminator='\n')
    w.writeheader();w.writerows(rows);return save(p,buf.getvalue().encode())
@lru_cache(None)
def parent():
    auth4();auth()
    v=read(D4s/'LOCK.json')
    assert v==read(Z4s/'lock.json')and driver()==v['driver']and CONFIG==v['search']
    assert all(hashfile(H4s/k)==h for k,h in v['adapter'].items())and all(hashfile(Z4s/k)==h for k,h in v['inputs'].items())
    assert v['binary']==BINARY
    return read(Z4s/'scope-candidate.gz')
def stream():
    rows=parent()
    for (part,j,x),r in zip(openings(),rows,strict=True):
        assert (x['r']['entry_key'],x['r']['world_key'],part,j,sha(raw(x['f'])))==(r['entry'],r['donor'],r['part'],r['shard'],r['public'])
        yield r,x['f']
def pre():
    import sealed4s,zipfile
    assert git('rev-parse','HEAD')==BASE and not git('diff','--cached','--name-only')
    assert git('branch','--show-current')=='research/m1-rep-9d2a'
    assert not git('diff','--name-only','08ee7379','HEAD','--','engine','experiments/combat-solve-4','docs/combat-solve-4')
    path=Path.home()/'Downloads/COMBAT-SOLVE-5.zip'
    with zipfile.ZipFile(path)as z:
        for s in z.namelist():assert z.read(s)==(KIT/Path(s).name).read_bytes()
    sealed4s.audit();locked();pinned(True)
    rows=parent();print(gate());print(len(rows),rows[0])
    print(Counter(k for r in rows for k in r['gaps']).most_common(90))
    print('effects',sorted(wide1.EFFECT),'rel',wide1.mixqa5.RELS,'pot',wide1.mixqa5.POTION)
    print('cards',list(enumerate(math5.KINDS)))
    print('combos',Counter(tuple(r['gaps'])for r in rows if r['gaps']).most_common(30))
    print('rosters',Counter((r['foe'],r['stage']!='deny')for r in rows))
    save('opening.json',dict(at=now(),head=BASE,kit=hashfile(path),snapshot=gate(),parent=hashfile(Z4s/'closed.json'),lock=hashfile(D4s/'LOCK.json'),n=len(rows),temporary=[]))
if __name__=='__main__':pre()
