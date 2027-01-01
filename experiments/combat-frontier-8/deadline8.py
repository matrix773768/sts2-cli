"""Posterior integration on the restricted two top-card problem only.
Never infer a probability from collisions between tickets."""
from lab8 import *
from itertools import combinations
def wins(deck):
    plus=[12 if c==('Anger',1)else 9 if c==('Anger',0)else 0 for c in deck]
    return F(sum(x+y>=11 for x,y in combinations(plus,2)),math.comb(len(deck),2))
def exact():
    guard()
    scripts=get(W/'physical-head.gz')
    desc=lambda c:(c['kind'],c['level'])
    trials=[];mass=F(0)
    for r in scripts:
        f=r['frames'][0];b=f['board'];hand=r['init']
        assert b['energy']==3 and not b['powers']and not b['potions']
        assert b['hp']==10 and b['enemies'][0]['hp']==71 and b['enemies'][0]['attack']==[12,2]
        assert b['enemies'][0]['block']==0 and dict(b['enemies'][0]['powers'])['Vulnerable']==5
        if r['mode']!='adaptive':continue
        # P+ draws the 4th unknown then one card from a reshuffle.
        left=Counter(desc(c) for c,n in b['bag']for _ in range(n))
        assert sum(left.values())==1
        discard=[desc(c)for c in b['discard']]
        assert len(discard)==31 and discard.count(('PommelStrike',1))==1
        assert discard.count(('Anger',1))==discard.count(('Anger',0))==2
        q=r['frames'][2]['board'];after=Counter(desc(c)for c,n in q['bag']for _ in range(n))
        c=desc(q['hand'][-1]);deck=discard+[('Dismantle',1)]
        assert after+Counter([c])==Counter(deck) and q['enemies'][0]['hp']==26
        assert desc(q['hand'][-2])in left
        # With D then P: D again, A then M, or P then up to two free attacks.
        chance=wins([v for v in deck if v[0]!='PommelStrike'])
        hit=(5+chance)/32
        # P first, then D and M or D and P. D isn't eligible for that reshuffle.
        pfirst=(4+wins([v for v in discard if v[0]!='PommelStrike']))/31
        assert pfirst<hit and chance==F(60,465)
        mass+=hit/24
        trials.append(dict(order=' '.join(k for k,u in hand[2:]),probability='1/24',DthenP=str(hit),Pfirst=str(pfirst),
           both='60/465',fail=str(1-hit),hp=str(16*hit)))
    assert len(trials)==len({t['order']for t in trials})==24
    table('RESHUFFLE',trials)
    result=[]
    for name,p in [('T',F(1,2)),('Plan',F(0)),('adaptive',mass),('new',F(3,4))]:
        subset=[r for r in scripts if r['mode']==name]
        assert len(subset)==24
        for r in subset:
            end=r['frames'][-1]
            assert end['settled']==r['hp']==r['kill']*16
            assert r['hp']==(10+6)*r['kill']
            actual=sum(max(0,a-b) for x in r['frames'][1:]for a,b in x['paid'])
            assert actual==r['paid'],(name,actual,r['paid'])
        if name!='adaptive':assert sum(x['kill']for x in subset)==24*p
        result.append(dict(mode=name,lethal=str(p),survive=str(p),death=str(1-p),expectedHP=str(16*p),
           expectedPaid6=str((1-p)*10),paid5=20,observed=sum(x['kill']for x in subset),observedN=24))
    table('DEADLINE',result)
    print(result)
def rare():
    import teacher8 as t,twice8 as g
    t.h.setup()
    z=get(Y/'final/Plan/w1252Boss.gz')
    seq=z['result']['world']['tape'][:30];b=z['b'];n=0;support={}
    with closing(t.h.port.Paired())as obs:
        for i in range(1500):
            if i%50==0:guard(False)
            ticket=787003000000+i*3529
            f=g.draw(obs,b,seq,ticket)
            x=seq+[g.identify(f,g.DAMAGE)]
            f=g.draw(obs,b,x,ticket)
            f=g.draw(obs,b,x+[g.identify(f,g.P)],ticket)
            if f['board']['hand'][-1]['kind']!=g.P:continue
            n+=1;doc=g.execute(obs,b,seq,ticket,'adaptive')
            hand=doc['frames'][3]['board']['hand'][-2:]
            n0=sum(g.hit(c)for c in hand if c['kind']==g.A)
            assert doc['kill']==int(n0>=11)
            support.setdefault(doc['kill'],doc)
            if len(support)==2:break
    log(W/'rare.gz',dict(n=i+1,second=n,proof=support));print(i+1,n,list(support))
if __name__=='__main__':exact()if sys.argv[1]=='exact'else rare()
