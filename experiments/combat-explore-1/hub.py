"""Isolated CE1 research job. No parent writes or restart."""
from pathlib import Path
import sys
HOME1=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME1.with_name('combat-diversity-2')))
import cd as parent
from cd import *
sys.path.insert(0,str(HOME1))
D1=HOME1
CD=parent.Z
Z=CD.parents[1]/'combat-explore-1/main'
L=D1/'results'
BASE='01de57e1dfee1cce954b9a52958254a54cbf0bb0'
SPEC=D1/'COMBAT-EXPLORE-1.md'
BEGIN=datetime.fromisoformat('2026-12-18T22:11:10+08:00')
FINISH=BEGIN+timedelta(minutes=100)
STOP=FINISH-timedelta(minutes=20)
SALT='CE1-v1-261218'
TRAIN=(26121881,26121882,26121883)
rp_table12.RES=L
def key(*v):return sig([SALT,*v])
def physical():
    parent.physical()
    assert sha(CD/'closed.json')=='ff8caa5b870f54398ee548055d12457493b72b46ee11f21e2ac0b00c4f0210ca'
    assert sha(SPEC)=='2636c20eac8107406702390a5c44be33091a01dfe8138cec076e7dafebb0292d'
    assert read(open_pin(read(P/'archive.json')['closed']))==read(P/'archive.json')['index']
    a=read(NAT/'results/archive.json')
    assert load(a['closed'])==a['meta']
def safe(late=False):
    assert __debug__ and power() and free()>105000000000 and now()<(FINISH-timedelta(seconds=60) if late else STOP)
    assert not any((Z/k).exists() for k in ('stop.json','closed.json','inventory.json.gz'))
def dispatch():
    task=sys.argv[1];assert task.startswith('rp_') and (D1/(task+'.py')).is_file()
    late=task in ('rp_review1','rp_audit1','rp_tables1','rp_charts1','rp_replica1','rp_test1','rp_final1','rp_scan1','rp_stats1')
    safe(late);physical()
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()==BASE
    Z.mkdir(parents=True,exist_ok=True)
    if not (Z/'start.json').exists():
        put(Z/'start.json',dict(head=BASE,branch='research/m1-rep-9d2a',clean=True,contract=sha(SPEC),policy=pin(POLICY) if POLICY.is_relative_to(ASSET) else sha(POLICY),
             start=BEGIN.isoformat(),deadline=FINISH.isoformat(),clock=now().isoformat(),free=free(),ac=power(),
             weight=WEIGHT,engines=obj(REG)['engines'],catalog=pin(RELEASE),salt=SALT,cd2=pin(CD/'closed.json'),cd1=pin(V/'closed.json'),outer=pin(U/'closed.json'),
             prior=pin(ce.Z/'closed.json'),data=pin(X/'closed.json')))
    for m in (d,d.base,d.base.env,d.base.infra):
        m.HERE,m.JOB,m.HEAD,m.START,m.END,m.FLOOR,m.CONTRACT=D1,Z,BASE,BEGIN,FINISH,105000000000,SPEC
    d.base.END=(FINISH+timedelta(seconds=90)) if late else STOP+timedelta(minutes=3)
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
