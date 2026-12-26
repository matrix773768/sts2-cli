"""Two opening offers without foresight. No action may be revoked after
seeing a second triple. Deployment is outside this experiment.
"""
from whiteqa5 import *
import copy
from functools import lru_cache
from reach5 import layer,ram,width5
from resource5 import stamp5
from signal5 import strip
CP='ColorlessPotion';AP='AttackPotion';SKIP='Skip'
A0=set('Bludgeon Dismantle TwinStrike IronWave Uppercut PerfectedStrike Bully SetupStrikeCard Spite Thunderclap Hemokinesis MoltenFist'.split())
C0=set('Production Prowess EternalArmor Shockwave UltimateDefend Fasten'.split())
@lru_cache(None)
def menu0(kind):
    return choose5.static_cards(kind)
def offered(kind):
    return sorted(menu0(AP))if kind==AP else WHITE
def compatible(a,c):
    return (a==SKIP or c==SKIP or a in A0 and c in C0)
def initial(f):
    b=copy.deepcopy(f['board']);assert b['potions']==[CP,AP]
    b['potions']=[];b['potion_slots']=[]
    return dict(board=b)
def opened(f,a=SKIP,c=SKIP,order='AC'):
    assert compatible(a,c)
    picks={'A':a,'C':c}
    cards={**menu0(AP),**menu0(CP)}
    z=choose5.public(f,None)
    for key in order:
        if picks[key]!=SKIP:z=choose5.public(z,cards[picks[key]])
    if a!=SKIP and c!=SKIP:z['triple']=True
    return z
def turns0(p,m,inp,order,policy):
    f=p(**inp)[0];b=initial(f);z=f;logged=[];scores=[];actions=[]
    planned=dict(A=SKIP,C=SKIP)
    for arm in order:
        kind=AP if arm=='A'else CP
        pos=z['board']['potions'].index(kind)
        [j]=[i for i,v in enumerate(z['detail'])if v.startswith('DrinkPotion')and f'potion_slot: {pos}' in v]
        y=p(actions=[j])[0];q=y['board']['choice'];assert q['skip']and q['kind']=='AddGeneratedFreeToHand'
        ids=[v[0]for v in q['options']]
        assert len(set(ids))==3 and set(ids)<=set(menu0(kind)) and len(y['detail'])==4
        options=[SKIP]+[k for k in ids if k in offered(kind)and compatible(k,planned['C'])and compatible(planned['A'],k)]
        frames={}
        for k in options:
            prep=dict(planned);prep[arm]=k
            frames[k]=opened(b,prep['A'],prep['C'],order)
        select,trace=policy(frames,m,arm)
        assert select in frames
        planned[arm]=select
        idx=3 if select==SKIP else ids.index(select)
        z=p(actions=[idx])[0]
        assert not z['paid']and not y['paid']
        assert frames[select]['board']==dict(z['board'],potions=[],potion_slots=[])
        logged.append(dict(arm=arm,observed=ids,select=select,hash=sha(raw(y)),next=sha(raw(z))))
        scores.append(trace);actions.extend([j,idx])
    f2=choose5.public(z,None)
    if SKIP not in planned.values():f2['triple']=True
    return f2,dict(origin=sha(raw(f)),actions=actions,offers=logged,examined=scores)
def pick(frames,m,arm):
    offer={}
    for k,f in frames.items():
        g=Game(f)
        q=m.solve(g,g.init,2,3,720000,131000)
        if 'act'not in q:q=m.solve(g,g.init,1,3,1200000,177000)
        offer[k]=dict(score=q.get('v',1000000),work=q.get('nodes'),stop=q.get('stop'))
    return min(offer,key=lambda k:(offer[k]['score'],k==SKIP,k)),offer
def policy(ver,tag):
    def single(ord):
        p=Probe('g3');m=Machine(ver);u=stamp(m)
        try:
            f,z=turns0(p,m,prefix(11353),ord,pick)
            y=rollout(p,m,f,wider);r=stamp(m)
            return dict(start=z,trace=y,peak=r[2],wall=r[0]-u[0],cpu=r[1]-u[1])
        finally:p.close();m.close()
    for order in ['AC','CA']:
        a=single(order);b=single(order)
        assert a['start']==b['start']and strip(a['trace'])==strip(b['trace'])
        store(f'generated/sequence/{tag}/{order}.gz',dict(first=a,second=b,at=now(),ver=ver))
        print(order,[z['select']for z in a['start']['offers']],a['trace']['loss'],now(),flush=True)
def verify(ver,tag,n):
    counts=Counter();bad=Counter();length=0
    p=Probe('g3');m=Machine(ver);rng=random.Random(241744)
    ids=iter(itertools.islice(masters('development'),72100,137800))
    for i in range(n):
        order=('AC','CA')[i%2]
        inp=dict(seed=seed(next(ids),0,0),init=True,control=dict(enc='TOADPOLES_WEAK',add=[],potions=[CP,AP]))
        seq=[];path=[]
        def choose(frames,m,arm):
            target=A0 if arm=='A'else C0
            eligible=sorted(set(frames)&target)
            act=min(eligible,key=lambda nm:(counts['/'.join(seq+[nm])],rng.random()),default=SKIP)
            seq.append(act);counts['/'.join(seq)]+=1
            return act,None
        def play1(g,s,m,v,j):
            easy=[a for a in v if a>=88 or a>0 and a<=64 and (a-1)//4+1 in (s[144],s[145])]
            act=rng.choice(easy if easy and i%4 else v)
            path.append(g.label(act));return act,None
        r=dict(inp=inp,order=order)
        try:
            y,log=turns0(p,m,inp,order,choose)
            r['opened']=log
            result=rollout(p,m,y,play1);length+=len(path);r['session']=result
        except (AssertionError,IndexError,StopIteration,ValueError,KeyError)as ex:
            t=traceback.extract_tb(ex.__traceback__)[-1];err=f'{t.name}/{t.lineno}';bad[err]+=1
            r.update(err=err,detail=str(ex)[:1400],reason=t.line,picks=seq,path=path)
            if sum(bad.values())<6:print(i,err,seq,t.line,str(ex)[:145],flush=True)
        store(f'generated/sequence/{tag}/trials/{i:05}.gz',r)
        if i%200==0:print(i,bad.most_common(2),now(),flush=True)
    p.close();m.close()
    print(n,length,bad,len(counts),now(),flush=True)
    store(f'generated/sequence/{tag}/test.json',dict(at=now(),count=n,ver=ver,length=length,cards=counts,issues=bad,code=hashfile(HOME/'whitepair5.py')))
if __name__=='__main__':
    if sys.argv[1]=='test':verify(*sys.argv[2:4],int(sys.argv[4]))
    if sys.argv[1]=='live':
        assert not read(J/f'generated/sequence/{sys.argv[3]}/test.json')['issues']
        policy(*sys.argv[2:4])
