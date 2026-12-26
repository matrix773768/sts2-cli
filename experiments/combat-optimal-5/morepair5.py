"""Incremental pairs. Old workload and old acceptance results remain immutable."""
from whitepair5 import *
import whitepair5,whitestudy5 as study
BASE=set(study.jobs())
A1=A0|set('PommelStrike Breakthrough BodySlam AshenStrike FightMe Mangle Stomp Unrelenting Whirlwind'.split())
C1=C0|set('Finesse MasterOfStrategy Scrawl Impatience Prolong Equilibrium'.split())
def setup():
    study.A0=whitepair5.A0=A1
    study.C0=whitepair5.C0=C1
    study.DOMAIN='widerpairs'
def new_jobs():
    return [x for x in sorted(itertools.product(A1,C1))if x not in BASE]
def plan(tag):
    z=read(J/f'generated/sequence/{tag}/test.json')
    assert not z['issues']and all((J/f'generated/sequence/{tag}/{n}.gz').exists()for n in ['CA','AC'])
    unseen=[]
    for a,c in new_jobs():
        if not (z['cards'].get(a+'/'+c,0)+z['cards'].get(c+'/'+a,0)):unseen.append((a,c))
        f=study.context(a,c);g=opened(initial(real(11353)),a,c,'CA')
        assert Game(f).code==Game(g).code and Game(f).init==Game(g).init
    assert not unseen,unseen
    store('reach/widerpairs/plan.json',dict(jobs=new_jobs(),at=now(),snap=hashfile(HOME/'whitestudy5.py'),extension=hashfile(HOME/'morepair5.py'),qa=tag))
    print(len(new_jobs()),now())
def report(pub):
    extra=new_jobs()
    study.DOMAIN='wpairs'
    old=study.jobs
    study.jobs=lambda:list(sorted(BASE))
    d,items,hist=study.atlas()
    study.jobs=old
    for a,c in extra:
        f=study.context(a,c)
        paths=J/f'reach/widerpairs/{study.name(a,c)}'
        arr=[]
        for p in sorted(paths.glob('*/result.json')):
            x=study.evidence5.norm(p)
            assert x['root']==sha(raw(f))
            if x['signature']:assert hashfile(p.parent/read(p)['file'])==x['signature']
            arr.append(x)
        z=study.evidence5.combine(arr)
        items.append(dict(attack=a,white=c,**z));d[a,c]=[study.F(z['lower']or 0),study.F(z['upper'])if z['upper']else None]
    print(Counter(x['proof']for x in items),now(),flush=True)
    rows=[];detail=[]
    for order in ['AC','CA']:
        (l,lo),(u,hi)=[study.recurse(d,order,j,True)for j in (0,1)]
        assert u==None or l<=u
        print(order,float(l),float(u)if u!=None else 'unproved',now(),flush=True)
        rows.append(dict(order=order,lower=str(l),upper=str(u),lo=float(l),hi=float(u)if u!=None else '',pairs=len(A1)*len(C1),closed=int(u==l)))
        detail.append(dict(order=order,lower=lo,upper=hi))
    if pub:
        sheet('JOINT-MENU',items);sheet('JOINT',rows);publish('JOINT-PROOF.json',detail)
if __name__=='__main__':
    setup();cmd=sys.argv[1]
    if cmd=='test':verify(*sys.argv[2:4],int(sys.argv[4]))
    if cmd=='live':
        assert not read(J/f'generated/sequence/{sys.argv[3]}/test.json')['issues']
        policy(*sys.argv[2:4])
    if cmd=='plan':plan(sys.argv[2])
    if cmd=='run':study.run(*map(int,sys.argv[2:]))
    if cmd in ('report','show'):report(cmd=='report')
