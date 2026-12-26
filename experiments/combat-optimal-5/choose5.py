"""Opening generation contract. The controller can always decline the offer.
It never inspects an unoffered card, RNG state or the stored solution of a combat.
"""
from offers5 import *
import copy
from compare5 import play as combat
PICKS=['Bludgeon','Dismantle','TwinStrike','IronWave','Uppercut','PerfectedStrike','Bully','SetupStrikeCard','Hemokinesis','MoltenFist','Thunderclap','Spite','Breakthrough','Rampage','Unrelenting','PommelStrike','Cinder','Headbutt','AshenStrike']
TOOLS=['BattleTrance','Bloodletting','EvilEye','Impervious','RageCard','ShrugItOff','Taunt','Tremble']
REALT={18642:('AttackPotion',''),11353:('AttackPotion','discard'),30178:('AttackPotion','energy'),19913:('SkillPotion','forge')}
def static_cards(kind):
    z=read(J/f'generated/offers/{kind}.gz')
    assert set(z['expected'])==set(z['freq'])==set(z['cards'])
    return z['cards']
def allowed(kind):
    return PICKS if kind=='AttackPotion'else TOOLS
def public(root,card):
    # The persistent deck remains unchanged. Use the combat multiset,
    # including the forged hand and the newly materialized entity.
    f=copy.deepcopy(root)
    b=f['board']
    if card is not None:b['hand'].append(copy.deepcopy(card))
    b['choice']=None
    f['deck']=keys(b);f['open_generation']=True
    return f
def finish(lab,m,frame,protocol):
    first=public(frame,None)
    def service(**args):
        if 'actions'not in args:return [first]
        return lab(**args)
    return combat(service,m,{},protocol)
def begin(lab,inp,kind,mode):
    f,=lab(**inp);initial=f
    taps=[];seen=[]
    if mode:
        b=f['board']
        assert b['potions'][0]=={'forge':'BlessingOfTheForge','energy':'EnergyPotion','discard':'ColorlessPotion'}[mode]
        [a]=[i for i,act in enumerate(f['detail'])if 'potion_slot: 0'in act and act.startswith('DiscardPotion'if mode=='discard'else 'DrinkPotion')]
        taps.append(a);f,=lab(actions=[a])
        assert not f['paid'] or all(r==s for r,s in f['paid'])
        seen.append(sha(raw(f)))
    assert f['board']['potions']==[kind]and not f['board']['choice']
    [a]=[j for j,row in enumerate(f['detail'])if 'DrinkPotion'in row];taps.append(a)
    f,=lab(actions=[a]);seen.append(sha(raw(f)))
    opts=f['board']['choice']
    assert opts['kind']=='AddGeneratedFreeToHand'and opts['skip']and not f['board']['potions']
    assert len(opts['options'])==3 and len(f['detail'])==4
    names=[r[0]for r in opts['options']]
    assert len(set(names))==3 and set(names)<=set(pool(kind))
    assert f['detail']==['CombatResolveChoice { option: Some('+str(i)+') }'for i in range(3)]+['CombatResolveChoice { option: None }']
    # Keep the offer list out of the state handed to continuation search.
    root=public(f,None)
    for key in ('menu','detail','index','full','paid'):root.pop(key,None)
    return root,dict(public=sha(raw(initial)),actions=taps,seen=seen,names=names)
def rate(root,card,m):
    g=Game(public(root,card))
    # A fixed, public one-turn score. The estimate need not be a bound.
    r=m.solve(g,g.init,1,3,2000000,220000)
    return dict(v=r.get('v',100000),stop=r.get('stop'),nodes=r.get('nodes'))
def commit(lab,m,root,state,kind,menu,pick=None):
    if pick is None:
        scores={'Skip':rate(root,None,m)}
        for name in state['names']:
            if name in allowed(kind):scores[name]=rate(root,menu[name],m)
        pick=min(scores,key=lambda k:(scores[k]['v'],k=='Skip',k))
        state['scores']=scores
    a=3 if pick=='Skip'else state['names'].index(pick)
    state['pick']=pick;state['actions'].append(a)
    actual,=lab(actions=[a])
    template=public(root,menu.get(pick))
    assert template['board']==actual['board']
    state['after']=sha(raw(actual))
    return actual
def test(ver,tag,n):
    lab=Probe('g3');m=Machine(ver);rng=random.Random(8971)
    inputs=[]
    seq=iter(itertools.islice(masters('development'),2000,5400))
    for j in range(n):
        for k,(kind,mode)in REALT.items():inputs.append((str(k),prefix(k),kind,mode))
        for enc in [IDS[7],IDS[0],'FUZZY_WURM_CRAWLER_WEAK','TOADPOLES_WEAK',IDS[17]]:
            for kind in ['AttackPotion','SkillPotion']:
                ctrl=dict(enc=enc,add=[],potions=[kind])
                inputs.append((enc,dict(seed=seed(next(seq),0,0),init=True,control=ctrl),kind,''))
    counts=Counter();bad=Counter();moves=0
    for j,(k,inp,kind,mode)in enumerate(inputs):
        root,state=begin(lab,inp,kind,mode)
        menu=static_cards(kind)
        selected=[name for name in state['names']if name in allowed(kind)]
        pick=min(selected,key=lambda x:counts[x])if selected else 'Skip'
        counts[pick]+=1
        def choose(g,s,m,v,i):
            w=[a for a in v if g.label(a).startswith('free')]
            return (rng.choice(w)if w and i%3==0 else rng.choice(v)),None
        result=dict(inp=inp,kind=kind,setup=mode,state=state)
        try:
            f=commit(lab,m,root,state,kind,menu,pick)
            row=finish(lab,m,f,choose)
            result['run']=row;moves+=len(row['tape'])
        except (ValueError,AssertionError,KeyError,IndexError)as e:
            error=(traceback.extract_tb(e.__traceback__)[-1])
            issue=f'{k}/{pick}/{error.name}/{error.lineno}'
            result['error']=issue;result['detail']=str(e)[:1300];bad[issue]+=1
            if sum(bad.values())<=4:print(issue,str(e)[:140],flush=True)
        store(f'generated/tests/{tag}/{j:05}.gz',result)
        if j%200==0:print(j,sum(bad.values()),now(),flush=True)
    m.close();lab.close()
    print(len(inputs),sum(bad.values()),moves,bad.most_common(4),now(),flush=True)
    store(f'generated/tests/{tag}.json',dict(ver=ver,at=now(),n=n,total=len(inputs),counts=counts,bad=bad,moves=moves))
if __name__=='__main__':test(sys.argv[1],sys.argv[2],int(sys.argv[3]))
