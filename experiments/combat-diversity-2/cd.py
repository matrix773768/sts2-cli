"""COMBAT-DIVERSITY-2. Isolated write domain and Windows Job clock."""
from pathlib import Path
import sys
D1=Path(__file__).resolve().parent
sys.path.insert(0,str(D1.with_name('combat-explore-0')))
import explore as ce
from explore import *
sys.path.insert(0,str(D1))
OU=D1.with_name('outer-diversity-1')
Z=ce.Z.parents[1]/'combat-diversity-2/main'
U=Z.parents[1]/'outer-diversity-1/main'
L=D1/'results'
V=Z.parents[1]/'combat-diversity-1/main'
C1=D1.with_name('combat-diversity-1')
sys.path.append(str(C1))
BASE='f9cd28d450adb4e8deb01caf0fba2e176a75db06'
SPEC=D1/'COMBAT-DIVERSITY-2.md'
BEGIN=datetime.fromisoformat('2026-12-18T20:16:12+08:00')
FINISH=BEGIN+timedelta(minutes=90)
STOP=FINISH-timedelta(minutes=15)
NATURAL='natural'
FOUR=('plain','iid','persistent','open')
FOCUS=('exhaust','block')
SALT='combat-diversity-2:v1'
rp_table12.RES=L
def digest(*v):return sig([SALT,*v])
def donor(s):return sig(['OD1-src',s])[:16]
def load(ref):return obj(open_pin(ref))
def physical():
    ce.physical()
    assert sha(SPEC)=='9cf5b052dee9d8fd4cb8267275a7a3d3e59d6cc80dee96d82d25e29c247f21a2'
    for k,h in [('combat-diversity-1','6c7e1d26ba9a1cd44f6fc0f687465586715e2d179837a5050da7d3f8f7b52148'),('outer-diversity-1','b95553ff57134cb02b1222d045ac75f2986a7e25fb8d49ee3eb6275df5db15ce'),
                ('combat-explore-0','3297216114db8f9a0975ff24d74818874dcd422de2d6224350239225d8defd17')]:
        a=read(D1.with_name(k)/'results/archive.json')
        assert a['closed']['sha256']==h and load(a['closed'])==a['meta']
def safe(late=False):
    assert __debug__ and power() and free()>105000000000 and now()<(FINISH-timedelta(seconds=60) if late else STOP)
    assert not any((Z/k).exists() for k in ('stop.json','closed.json','inventory.json.gz'))
def dispatch():
    task=sys.argv[1];assert task.startswith('rp_') and (D1/(task+'.py')).is_file()
    late=task in ('rp_review','rp_tables','rp_cost','rp_check','rp_verify','rp_final')
    safe(late);physical()
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()==BASE
    Z.mkdir(parents=True,exist_ok=True)
    if not (Z/'start.json').exists():
        put(Z/'start.json',dict(head=BASE,branch='research/m1-rep-9d2a',clean=True,contract=sha(SPEC),policy=pin(POLICY) if POLICY.is_relative_to(ASSET) else sha(POLICY),
             start=BEGIN.isoformat(),deadline=FINISH.isoformat(),clock=now().isoformat(),free=free(),ac=power(),
             weight=WEIGHT,engines=obj(REG)['engines'],catalog=pin(RELEASE),salt=SALT,cd1=pin(V/'closed.json'),outer=pin(U/'closed.json'),
             prior=pin(ce.Z/'closed.json'),data=pin(X/'closed.json')))
    for m in (d,d.base,d.base.env,d.base.infra):
        m.HERE,m.JOB,m.HEAD,m.START,m.END,m.FLOOR,m.CONTRACT=D1,Z,BASE,BEGIN,FINISH,105000000000,SPEC
    d.base.END=FINISH if late else STOP+timedelta(seconds=90)
    def sample(m,title):
        v=m.sample()
        if (v['free_bytes']<=105000000000 or v['power']['ac']!=1) and not (Z/'stop.json').exists():
            put(Z/'stop.json',dict(module=title,at=now().isoformat()))
        return v
    d.base.sample=sample
    import msvcrt
    with (Z/(task+'.lock')).open('a+b') as h:
        h.seek(0);msvcrt.locking(h.fileno(),msvcrt.LK_NBLCK,1)
        d.base.main(*sys.argv[1:])
if __name__=='__main__':dispatch()
