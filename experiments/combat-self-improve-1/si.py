"""SI1 clock, admission, identity and isolated Job supervision."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.with_name('combat-explore-1')))
import hub,service1
from hub import *
from service1 import runpool,setup,valid,pair_check,first
sys.path.insert(0,str(HERE))
D1=HERE
CEX=hub.Z
Z=CEX.parents[1]/'combat-self-improve-1/main'
L=D1/'results'
BASE='2b58bf02aaec954e08fcabb65b2cdca7d059ca87'
SPEC=D1/'COMBAT-SELF-IMPROVE-1.md'
BEGIN=datetime.fromisoformat('2026-12-18T23:31:12+08:00')
FINISH=BEGIN+timedelta(hours=10)
STOP=FINISH-timedelta(minutes=90)
EVAL=FINISH-timedelta(minutes=30)
SALT='SI1-v1'
TRAIN=(26121901,26121902)
rp_table12.RES=L
def key(*v):return sig([SALT,*v])
def physical():
    hub.physical()
    assert sha(CEX/'closed.json')=='bfea5a90fb0d2b79e3f088a51db734247b7da40dd927b58a0fbdee18608004db'
    z=read(hub.L/'archive.json')
    assert load(z['closed'])==z['meta']
    for k,h in z['meta']['source'].items():
        assert hashlib.sha256((REPO/k).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==h,k
    assert sha(SPEC)=='5e1a4c3d40486bf4047c5857fe39d44ffd05cbb5d5f8fa1a6c1cb3021db04f6e'
    for line in (D1/'SHA256SUMS').read_text().splitlines():
        h,k=line.split('  ');assert sha(D1/k)==h
    for k in read(CD/'build/active.json')['binaries'].values():open_pin(k)
def timing():
    init=read(Z/'start.json')
    assert init['head']==BASE and init['start']==BEGIN.isoformat() and init['deadline']==FINISH.isoformat()
    return max((now()-BEGIN).total_seconds(),time.monotonic()-init['tick'])
def safe(late=False):
    bound=datetime.fromisoformat(os.environ.get('SI_CUT',EVAL.isoformat()))
    assert __debug__ and power() and free()>105000000000 and now()<bound
    assert not any((Z/k).exists() for k in ('stop.json','closed.json','inventory.json.gz'))
    if (Z/'start.json').exists():assert timing()<(bound-BEGIN).total_seconds()
def inside(root):
    assert root.resolve().is_relative_to(Z.resolve()) and root.resolve()!=Z.resolve(),root
    return root
def work():
    p=inside(Z/'work'/f'{os.getpid()}-{time.time_ns()}')
    p.mkdir(parents=True);return p
service1.safe=safe;service1.work=work;service1.Z=Z
def ids():return obj(Z/'ids.json.gz')['roles']
def plan():return read(Z/'lock.json')['tier']
def path(mode,g):return Z/mode/f'g{g:02d}'
def tag(a,g,s):return f"{'U' if g==1 else a}{g:02d}-{s}"
def done(mode,g):return read(path(mode,g)/'learn.json')
def sources(mode,g):
    return {W:WEIGHT['ckpt'],**({} if g==1 else {tag('S',g-1,s):done(mode,g-1)['final'][tag('S',g-1,s)]['ref'] for s in seeds(mode)})}
def seeds(mode):return TRAIN[:1] if mode=='pilot' else TRAIN[:plan()['seeds']]
def dispatch():
    task=sys.argv[1];assert task.startswith('rp_') and (D1/(task+'.py')).is_file()
    if task in ['rp_stats_si','rp_checks_si','rp_tables_si','rp_finish_si']:cut=FINISH-timedelta(minutes=5)
    elif any(v in sys.argv for v in ('confirm','whole','reverse','sealed')):cut=EVAL
    else:cut=STOP
    os.environ['SI_CUT']=cut.isoformat()
    safe();physical()
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()==BASE
    Z.mkdir(parents=True,exist_ok=True)
    if not (Z/'start.json').exists():
        assert task=='rp_ids_si'
        put(Z/'start.json',dict(head=BASE,branch='research/m1-rep-9d2a',clean=True,prior_active=False,contract=sha(SPEC),
             tick=time.monotonic()-(now()-BEGIN).total_seconds(),policy=sha(POLICY),python=sys.version,cpus=os.cpu_count(),
             start=BEGIN.isoformat(),deadline=FINISH.isoformat(),clock=now().isoformat(),free=free(),ac=power(),volumes=[str(Z.anchor)],
             weight=WEIGHT,engines=obj(REG)['engines'],catalog=pin(RELEASE),salt=SALT,cd2=pin(CD/'closed.json'),cd1=pin(V/'closed.json'),outer=pin(U/'closed.json'),
             prior=pin(CEX/'closed.json'),data=pin(X/'closed.json')))
    for m in (d,d.base,d.base.env,d.base.infra):
        m.HERE,m.JOB,m.HEAD,m.START,m.END,m.FLOOR,m.CONTRACT=D1,Z,BASE,BEGIN,FINISH,105000000000,SPEC
    d.base.END=cut+timedelta(minutes=3)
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
