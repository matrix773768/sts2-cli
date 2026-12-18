"""No combat driver is used. The old Job guard owns each production process tree."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.with_name('combat-train-1')))
from session import *
sys.path.insert(0,str(D))
O=D.with_name('outer-explore-0')
Z=R.parents[1]/'outer-diversity-1/main'
U=Z.parents[1]/'outer-explore-0/main'
L=D/'results'
SIM=ASSET/'engine-builds/rep12a1-v1/simulation'
BASE='63e9a33393f3f9bf4b67263ac52d5abf0beb639d'
SPEC=D/'OUTER-DIVERSITY-1.md'
DESIGN=REPO/'docs/sts2-experience-framework.md'
BEGIN=datetime.fromisoformat('2026-12-18T17:51:29+08:00')
rp_table12.RES=L
ARMS=('plain','iid','persistent','open')
SEED=26121851
INIT=['StrikeIronclad']*5+['DefendIronclad']*4+['Bash','AscendersBane']
def safe():
    assert __debug__ and power() and free()>105000000000
    assert not any((Z/k).exists() for k in ('closed.json','stop.json','inventory.json.gz'))
def physical():
    assert sha(POLICY)=='8833d1c57bc553f31c9f96a2a8f9960481f1ae06569a44b87e6798c845b97973'
    assert sha(SPEC)=='2b689a58cc1a3f42856ada9624581098bdf4846b3271d74226f09396fdc48c76'
    assert sha(U/'closed.json')=='c5e5124cf8677249638450c2e675bafafc5a762c9ddf721cc4ac692d49d18491'
    assert sha(U.parents[1]/'combat-explore-0/main/closed.json')=='3297216114db8f9a0975ff24d74818874dcd422de2d6224350239225d8defd17'
    for r in ['outer-explore-0','combat-explore-0']:
        receipt=read(D.with_name(r)/'results/archive.json')
        assert read(open_pin(receipt['closed']))==receipt['meta']
    assert sha(RELEASE)=='796f8cd337c56e53343c38c6918b6acfd4965ee8198e2fa555970f64dd12bd9a'
def dump(path,data):
    if path.exists():
        assert packed(obj(path))==packed(data),path
        return pin(path)
    return put(path,data)
def load(ref):return obj(open_pin(ref))
def one(n):return hashlib.sha256(packed(['OD1-src',n])).hexdigest()[:16]
def begin():
    safe();physical()
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()==BASE
    Z.mkdir(parents=True,exist_ok=True)
    if not (Z/'start.json').exists():
        put(Z/'start.json',dict(head=BASE,branch='research/m1-rep-9d2a',initial_clean=True,start=BEGIN.isoformat(),
             setup=now().isoformat(),free=free(),ac=power(),policy=sha(POLICY),contract=sha(SPEC),design=sha(DESIGN),
             zip='224f3d2d5a0470425ea097c5614d7989f4b620bd4ba86b76fc88854acb8757a1',
             release=pin(RELEASE),parent=pin(U/'closed.json'),python=sys.version,seed=SEED,workers=6))
    import msvcrt
    with (Z/'running.lock').open('a+b') as h:
        h.seek(0);msvcrt.locking(h.fileno(),msvcrt.LK_NBLCK,1)
        safe()
        for m in (d,d.base,d.base.env,d.base.infra):
            m.HERE,m.JOB,m.HEAD,m.START,m.END,m.FLOOR,m.CONTRACT=D,Z,BASE,BEGIN,now()+timedelta(hours=3),105000000000,SPEC
        def sample(m,title):
            v=m.sample()
            if (v['free_bytes']<=105000000000 or v['power']['ac']!=1) and not (Z/'stop.json').exists():
                put(Z/'stop.json',dict(module=title,at=now().isoformat()))
            return v
        d.base.sample=sample
        assert (D/(sys.argv[1]+'.py')).is_file()
        d.base.main(*sys.argv[1:])
if __name__=='__main__':begin()
