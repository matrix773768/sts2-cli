"""Frozen test: old fixed versions and one new actor. No training."""
from trial import *
grid=list(itertools.product((1,2,3,4,5),(14,15,18,19,22)))
controls='A1,A2,clock,plan0'
arms=[(12,'F21,U21,F00,F20'),(7,controls+',F21'),(12,'A1,A2,clock')]
def register():
    assert all(roots(*j)for j in grid)
    lock('LOCK-TECH',dict(cells=grid,run=arms,main='F21@12',mechanism='U21@12',technical=controls+' at 7, minimum mean R, tie within 1e-8 to faster',budget='see TRANSFER.md',metric='Rnew - Rold <= .1 mean and .5 worst, speed ratio >=2, mechanism net positive in >=2 enemy groups and after dropping largest'),
         [W/'dev2.exe',W/'adapters.rs',W/'engine.rs',D/'TRANSFER.md',OLD/'front.rs',AW/'front.exe',W/'pilot-ts-clock.csv',W/'dev2-parity.csv'])
def rc(i,a,h,methods,tag,exe='dev2'):
    out=[]
    for depth in (26,40):
        path=namepath(tag+'-'+str(depth),'flow',i,a)
        raw=execute(exe,'flow',i,a,depth,h,0,methods,path)
        block=scores(raw,i,a)
        assert len(block)==len(methods.split(','))
        if not any(x['mass']for x in block):break
    for m in block:
        assert m['R'] is None or m['R']>-2e-8
        out.append(dict(**m,h=h,depth=depth))
    return out
def job(pair):
    j,k=pair
    h,r=arms[k]
    try:
        b=rc(*j,h,r,'tx'+str(k))
        print(j,k,[round(x['R'],6)if x['R']!=None else x['mass'] for x in b],flush=True)
        return b
    except Exception as issue:
        print(j,k,'ERROR',str(issue)[:400],flush=True)
        return []
def compute(lanes):
    pre=read(D/'LOCK-TECH.json')
    assert pre['sha256']['combat-frontier-2/dev2.exe']==digest(W/'dev2.exe')
    seq=[(j,k)for k in range(len(arms))for j in grid]
    with ThreadPoolExecutor(lanes)as pool:
        res=list(pool.map(job,seq))
    if not all(res):raise ValueError('see run records')
    save(D/'TRANSFER.csv',itertools.chain.from_iterable(res))
if __name__=='__main__':
    if sys.argv[1]=='register':register()
    else:compute(int(sys.argv[1]))
