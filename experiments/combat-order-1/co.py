"""CO1 clock, admission, identity and isolated Job supervision."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.with_name('combat-self-improve-1')))
import si
import hub,service1
from hub import *
from service1 import runpool,setup,valid,pair_check,first
sys.path.insert(0,str(HERE))
D1=HERE
CEX=hub.Z
SI=si.Z
Z=CEX.parents[1]/'combat-order-1/main'
L=D1/'results'
BASE='67f2157fa9d47927294864fcf98fb92c6b27fe1e'
SPEC=D1/'COMBAT-ORDER-1.md'
BEGIN=datetime.fromisoformat('2026-12-19T14:55:23+08:00')
FINISH=BEGIN+timedelta(hours=2)
STOP=FINISH-timedelta(minutes=20)
EVAL=FINISH-timedelta(minutes=4)
SALT='CO1-v1'
TRAIN=(26121911,26121912)
rp_table12.RES=L
def key(*v):return sig([SALT,*v])
def physical():
    si.physical()
    assert sha(SI/'closed.json')=='3987349344d4e4aae50ec8067739ec164b52deb77c6b7f5aefd28795bf718bad'
    p=read(si.L/'archive.json')
    assert load(p['closed'])==p['meta']
    for k,v in p['meta']['source'].items():
        assert hashlib.sha256((REPO/k).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==v,k
    assert sha(REPO/'docs/combat-order-design.md')==sha(D1/'COMBAT-ORDER-DESIGN.md')
    for line in (D1/'SHA256SUMS').read_text().splitlines():
        h,k=line.split('  ');assert sha(D1/k)==h
    for k in read(CD/'build/active.json')['binaries'].values():open_pin(k)
def timing():
    init=read(Z/'start.json')
    assert init['head']==BASE and init['start']==BEGIN.isoformat() and init['deadline']==FINISH.isoformat()
    return max((now()-BEGIN).total_seconds(),time.monotonic()-init['tick'])
def safe(late=False):
    bound=datetime.fromisoformat(os.environ.get('CO_CUT',EVAL.isoformat()))
    assert __debug__ and power() and free()>90000000000 and now()<bound
    assert not any((Z/k).exists() for k in ('stop.json','closed.json','inventory.json.gz'))
    if (Z/'start.json').exists():assert timing()<(bound-BEGIN).total_seconds()
def inside(root):
    assert root.resolve().is_relative_to(Z.resolve()) and root.resolve()!=Z.resolve(),root
    return root
def work():
    p=inside(Z/'work'/f'{os.getpid()}-{time.time_ns()}')
    p.mkdir(parents=True);return p
service1.safe=safe;service1.work=work;service1.Z=Z
def plan():return read(Z/'lock.json')
def seeds(mode):return TRAIN[:1] if mode=='pilot' else TRAIN[:plan()['k']]
def ids():return obj(Z/'reserve.json.gz')['roles']
def dispatch():
    task=sys.argv[1];assert task.startswith('rp_') and (D1/(task+'.py')).is_file()
    cut=EVAL if task in ('rp_check_co','rp_stats_co','rp_cases_co','rp_report_co') else STOP
    os.environ['CO_CUT']=cut.isoformat()
    safe();physical()
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()==BASE
    Z.mkdir(parents=True,exist_ok=True)
    if not (Z/'start.json').exists():
        assert task=='rp_build_co' or task=='rp_ids_co'
        put(Z/'start.json',dict(head=BASE,branch='research/m1-rep-9d2a',clean=True,prior_active=False,contract=sha(SPEC),
             tick=time.monotonic()-(now()-BEGIN).total_seconds(),policy=sha(POLICY),python=sys.version,cpus=os.cpu_count(),
             start=BEGIN.isoformat(),deadline=FINISH.isoformat(),clock=now().isoformat(),free=free(),ac=power(),volumes=[str(Z.anchor)],
             weight=WEIGHT,engines=obj(REG)['engines'],catalog=pin(RELEASE),salt=SALT,cd2=pin(CD/'closed.json'),cd1=pin(V/'closed.json'),outer=pin(U/'closed.json'),
             prior=pin(SI/'closed.json'),start_free=103824670720,stop=90000000000,data=pin(X/'closed.json')))
    for m in (d,d.base,d.base.env,d.base.infra):
        m.HERE,m.JOB,m.HEAD,m.START,m.END,m.FLOOR,m.CONTRACT=D1,Z,BASE,BEGIN,FINISH,90000000000,SPEC
    d.base.END=cut+timedelta(minutes=3)
    def sample(m,title):
        v=m.sample()
        if (v['free_bytes']<=90000000000 or v['power']['ac']!=1) and not (Z/'stop.json').exists():
            put(Z/'stop.json',dict(module=title,at=now().isoformat()))
        return v
    d.base.sample=sample
    import msvcrt
    with (Z/(task+'.lock')).open('a+b') as h:
        h.seek(0);msvcrt.locking(h.fileno(),msvcrt.LK_NBLCK,1)
        d.base.main(*sys.argv[1:])
if __name__=='__main__':dispatch()
