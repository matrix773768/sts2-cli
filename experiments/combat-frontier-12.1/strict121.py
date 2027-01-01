"""Extra, non-calibrating Q1 field tests from exact native five-card supports."""
from double121 import *
from contracts12 import Contract,align
from questions12 import queries
import evidence12 as ev
import net12 as net
def label(n,q):
    if n['unresolved']:return None
    t=q.target;x=n['nodes'];root=x[0]
    if not distinct(root['b'],t):return None
    start=root['b']['enemies'][t];uid=root['ids'][t]
    # Only live, legal stops within the original three-card prefix.
    hits=[]
    for i,y in enumerate(x):
        u=y.get('b')
        if not u or u['choice']:continue
        if len(u['enemies'])<=t or y.get('ids',root['ids'])[t]!=uid:return None
        a=u['enemies'][t]
        if a['kind']!=start['kind']or not living(a):return None
        if start['hp']-a['hp']>=q.damage and u['block']>=q.block:hits.append(moves(x,i))
    return hits
def run():
    guard()
    model=ev.load();states=set();out=[];rejected=Counter()
    allow={'StrikeIronclad','DefendIronclad','Bash','PerfectedStrike','Anger','Inflame','DemonFormCard','Bully',
            'Infection','AscendersBane','Rampage','Headbutt','SetupStrikeCard','DingyDagger','Spite'}
    with closing(Probe())as pr:
        for p in sorted((W/'double').glob('*.gz')):
            v=read(p);r=v['r'];k=r['id']
            if type(v['cells'][-1])!=dict:continue
            ref=read(W/f"paid/{v['origin']}/{p.name}")
            for i,z in enumerate(v['cells']):
                c=z['deck'];key=sig(c)
                if key in states:continue
                states.add(key)
                if not all(e['kind']in allow for e,n in c['bag']):rejected['mechanic']+=1;continue
                q=queries(c)[0];b=ref['sides'][i//2]
                sq=r['prefix']+b['side'];seq=sq+z['first']['tape']
                if not distinct(c,q.target):continue
                rhs=Contract(ev.address(c),str((q.target,c['enemies'][q.target]['kind'])),'C','one',
                    'pre-reveal live prefix','feasible','event','higher','existential no potion','native draw',(6,5,0,3))
                assert align(ev.descriptors(c),rhs)
                proof=[]
                for arm in z['branches']:
                    a=pr(k,seq,depth=3,cap=2048,fork=[r['step'],b['key']],fork2=[len(sq),arm['seed']])
                    assert a['nodes'][0]['b']==arm['d']
                    y=label(a,q)
                    if y is None:break
                    proof.append([arm['seed'],arm['mass'],y,sig(a)])
                if len(proof)!=len(z['branches']):rejected['open']+=1;continue
                truth=sum(m for s,m,y,u in proof if y)/z['den']
                score=ev.features(model,[c],battle(k)['public']['deck'])[0]
                pred=float(score[2])
                out.append(dict(root=p.stem,slot=i,id=k,contract=vars(rhs),gold=truth,price=pred,
                            residual=truth-pred,den=z['den'],proof=proof,inventory=sorted(e['kind']for e,n in c['bag'])))
    print(len(out),len({tuple(x['inventory'])for x in out}),rejected)
    save(W/'frozen/strict.gz',dict(rejected=rejected,rows=out))
if __name__=='__main__':run()
