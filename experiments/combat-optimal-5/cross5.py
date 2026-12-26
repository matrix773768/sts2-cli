"""Restricted additional attack x neutral pairs. Single new template,
no competing drain, draw-on-attack, variable deck growth or rare fetch."""
from neutral5 import *
import pactqa5,whitepair5
attacks=set('Bludgeon BodySlam Breakthrough Bully Dismantle FightMe Hemokinesis IronWave MoltenFist PerfectedStrike Rampage SetupStrikeCard Spite Stomp Thunderclap TwinStrike Unrelenting Uppercut Whirlwind'.split())
neutrals=set(EXTRA)-{'Anointed'}
class Cross(Model):
    def __init__(self,f):
        if f.get('triple'):
            Game.__init__(self,f)
            assert self.enemy==105 and not f['board']['powers']and not f['board']['potions']
            cards=[KINDS[k]for k in self.count if k>3]
            assert len(cards)==2 and len(set(cards)&attacks)==len(set(cards)&neutrals)==1
        else:super().__init__(f)
def activate():
    config()
    for mod in (math5,compare5,reach5,floor5,choose5,pactqa5,a,w):mod.Game=Cross
    a.A0=w.A0=attacks
    a.C0=w.C0=neutrals
def check(tag,n,offset):
    activate()
    # Keep previously allocated development histories separate.
    src=inspect.getsource(a.verify).replace("72100,137800",f"{offset},{offset+n}")
    env=vars(a).copy()
    exec(src,env)
    env['verify']('wxp16',tag,n)
def plan(tag):
    d=J/f'generated/sequence/{tag}'
    z=read(d/'test.json');assert not z['issues']
    activate()
    jobs=list(itertools.product(sorted(attacks),sorted(neutrals)))
    random.Random(5917).shuffle(jobs)
    for atk,cp in jobs:
        assert sum(z['cards'].get(k,0)for k in (atk+'/'+cp,cp+'/'+atk))>0,(atk,cp)
        f=Cross(w.context(atk,cp))
        g=Cross(a.opened(a.initial(real(11353)),atk,cp,'CA'))
        assert (f.code,f.init)==(g.code,g.init)
    a.policy('wxp16',tag)
    store('reach/crosswhite/plan.json',dict(at=now(),jobs=jobs,snap=hashfile(HOME/'cross5.py'),qa=tag))
def go(j,n,secs):
    activate()
    cfg=read(J/'reach/crosswhite/plan.json')
    assert cfg['snap']==hashfile(HOME/'cross5.py')
    stop=time.monotonic()+secs
    for atk,cp in cfg['jobs'][j::n]:
        k=w.name(atk,cp);end=J/f'reach/crosswhite/{k}/end.json'
        if end.exists():continue
        t=1;tr=[]
        f=w.context(atk,cp)
        while t<=12:
            while reach5.ram()[1]<7300000000 and left()>3300 and time.monotonic()<stop:time.sleep(7)
            if left()<3300 or time.monotonic()>=stop:return
            u=reach5.width5(Cross(f),t,0)
            if not u:break
            q=reach5.layer(k,f,0,t,'crosswhite',42000000,'crosswhite','wxp'+str(u),2570000)
            tr.append((t,q['status']))
            if q['status']not in ('lower','feasible','interval')or q['solve']['nodes']>34500000:break
            t+=2 if t>=3 and q['solve']['nodes']<2900000 else 1
        store(end,dict(tr=tr,at=now(),key=k))
if __name__=='__main__':
    op=sys.argv[1]
    if op=='test':check(sys.argv[2],*map(int,sys.argv[3:]))
    if op=='plan':plan(sys.argv[2])
    if op=='go':go(*map(int,sys.argv[2:]))
