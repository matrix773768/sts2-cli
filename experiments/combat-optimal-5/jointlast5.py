"""Late compositional test on an unmodified dev encounter. No multi-play
passives with play counters or discard redirection in this contract."""
from morelast5 import *
import whitepair5 as a,whitestudy5 as w,pactqa5
attacks=set('Bludgeon BodySlam Breakthrough Bully Dismantle FightMe Hemokinesis IronWave MoltenFist PerfectedStrike Rampage SetupStrikeCard Spite Stomp Thunderclap TwinStrike Unrelenting Uppercut Whirlwind'.split())
neutrals=set('Omnislice Volley ThinkingAhead Automation Purity'.split())
class Cross(Last):
    def __init__(self,f):
        if not f.get('triple'):return super().__init__(f)
        Game.__init__(self,f)
        assert self.n==13 and self.enemy==105 and not f['board']['powers'] and not f['board']['potions']
        cards=[KINDS[k]for k in self.count if k>3]
        assert len(cards)==2 and len(set(cards)&attacks)==len(set(cards)&neutrals)==1
        assert set(dict(f['board']['relics']))<={'BurningBlood','PhialHolster'}
def activate():
    enable()
    for mod in (math5,compare5,reach5,floor5,choose5,pactqa5,a,w,line5):mod.Game=Cross
    a.WHITE=w.WHITE=sorted(neutrals)
    a.A0=w.A0=attacks
    a.C0=w.C0=neutrals
def compile_joint():
    def gen(n,modules):
        d=J/'build/ls2';assert hashfile(d/'math.rs')==read(d/'meta.json')['src']
        src=(d/'math.rs').read_text('utf8')
        # Before the final click the selected physical cards still exist. Once
        # committed they cannot get the one-turn grant again (no more draw).
        for a,b in [
            ('if z.x[CHOICE]==21{z.x[WAIT]=0}', 'if z.x[CHOICE]==21{z.x[WAIT]=0;settle_grant(z)}'),
            ('if z.h==0||z.x[WAIT]==0{z.x[CHOICE]=0;z.x[WAIT]=0}', 'if z.h==0||z.x[WAIT]==0{z.x[CHOICE]=0;z.x[WAIT]=0;settle_grant(z)}'),
            ('if z.x[CHOICE]==20{','if z.x[CHOICE]==20{if z.x[CHEAP]==k as u8+1{z.x[CHEAP]=0}')]:
            assert src.count(a)==1
            src=src.replace(a,b)
        return src+"""
fn settle_grant(z:&mut State){
    if z.x[CHEAP]>0&&count(z.h,z.x[CHEAP]as usize-1)==0{z.x[CHEAP]=0}
}
"""
    mathbuild.generate=gen
    mathbuild.build('ly2',16)
def check(tag,n,offset):
    activate()
    src=inspect.getsource(a.verify).replace("72100,137800",f"{offset},{offset+n}").replace("HOME/'whitepair5.py'","HOME/'jointlast5.py'")
    env=vars(a).copy()
    exec(src,env)
    env['verify']('ly2',tag,n)
def plan(tag):
    z=read(J/f'generated/sequence/{tag}/test.json')
    assert not z['issues']and not read(J/'diff/lst2.json')['bad']
    activate()
    jobs=list(itertools.product(sorted(attacks),sorted(neutrals)))
    random.Random(795311).shuffle(jobs)
    for atk,cp in jobs:
        assert sum(z['cards'].get(k,0)for k in (atk+'/'+cp,cp+'/'+atk))>0,(atk,cp)
        f=Cross(w.context(atk,cp))
        g=Cross(a.opened(a.initial(real(11353)),atk,cp,'CA'))
        assert (f.code,f.init)==(g.code,g.init)
    a.policy('ly2',tag)
    store('reach/finalcross/plan.json',dict(at=now(),jobs=jobs,snap=hashfile(HOME/'jointlast5.py'),qa=tag))
def go(j,n):
    activate()
    cfg=read(J/'reach/finalcross/plan.json')
    assert cfg['snap']==hashfile(HOME/'jointlast5.py')
    for atk,cp in cfg['jobs'][j::n]:
        k=w.name(atk,cp);end=J/f'reach/finalcross/{k}/end.json'
        if end.exists():continue
        t=1;tr=[]
        f=w.context(atk,cp)
        while t<=11:
            while reach5.ram()[1]<7600000000 and left()>2600:time.sleep(7)
            if left()<2600:return
            u=reach5.width5(Cross(f),t,0)
            if not u or u>16:break
            q=reach5.layer(k,f,0,t,'finalcross',23900000,'finalcross','ly2',1380000)
            tr.append((t,q['status']))
            if q['status']not in ('lower','feasible','interval')or q['solve']['nodes']>20000000:break
            t+=2 if t>=3 and q['solve']['nodes']<2500000 else 1
        store(end,dict(tr=tr,at=now(),key=k))
if __name__=='__main__':
    op=sys.argv[1]
    if op=='build':compile_joint()
    if op=='test':check(sys.argv[2],*map(int,sys.argv[3:]))
    if op=='plan':plan(sys.argv[2])
    if op=='go':go(*map(int,sys.argv[2:]))
