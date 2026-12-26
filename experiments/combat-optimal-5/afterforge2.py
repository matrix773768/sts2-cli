"""The second drink can also upgrade the newly granted free Skill.
Register mechanics on fresh controls before evaluating the development root."""
from nested5 import *
import traceback
HERE2=J/'generated/afterforge'
K='SkillPotion';B='BlessingOfTheForge';X='InfernalBlade';S='Skip'
def start(p,inp):
    f,=p(**inp)
    assert f['board']['potions']==[B,K]
    [cmd]=[j for j,d in enumerate(f['detail']) if d.startswith('DrinkPotion')and 'potion_slot: 1'in d]
    e,=p(actions=[cmd]);q=e['board']['choice']
    assert q['kind']=='AddGeneratedFreeToHand'and q['skip']
    choices=[v[0]for v in q['options']]
    assert len(choices)==len(set(choices))==3 and not e['paid']
    return dict(origin=sha(raw(f)),seen=sha(raw(e)),cmd=cmd,choices=choices)
def reveal(p,log,pick):
    i=3 if pick==S else log['choices'].index(pick)
    z,=p(actions=[i])
    assert not z['paid']and z['board']['potions']==[B]
    if i!=3:assert z['board']['hand'][-1]==choose5.static_cards(K)[pick]
    [cmd]=[j for j,d in enumerate(z['detail'])if d.startswith('DrinkPotion')]
    f,=p(actions=[cmd])
    assert not f['board']['potions']and not f['paid']
    log.update(sc=i,forge=cmd,choose=pick,a=sha(raw(z)),b=sha(raw(f)))
    if i!=3:
        v=f['board']['hand'][-1]
        assert v['kind']==pick and v['level']==1 and v['cost_modifiers']==([]if pick=='Cascade'else [[0,13]])
    return f
def run(tag,n,first):
    rng=random.Random(21698)
    p=Probe('g3');m=Machine('nx32')
    counts=Counter();fail=Counter();steps=Counter();catalog={};attacks=Counter()
    source=iter(itertools.islice(masters('development'),first,None))
    extra=[[v['kind'],v['level']]for v in real(19913)['deck'][11:]]
    domain=set(choose5.static_cards(K))-{ 'Stoke' }
    for j in range(n):
        kind=j%3
        control=dict(enc=['SHRINKER_BEETLE_WEAK','FUZZY_WURM_CRAWLER_WEAK',IDS[7]][kind],potions=[B,K],add=[])
        if not kind:control.update(add=extra,upgrade=[1])
        inp=dict(seed=seed(next(source),0,0),init=True,control=control)
        log=start(p,inp)
        pick=S if j%29==0 else min(sorted(domain&set(log['choices'])),key=lambda k:(counts[k],rng.random()))
        counts[pick]+=1;trace=[]
        def chooser(g,s,m,v,k):
            free=[a for a in v if a>=88]
            act=rng.choice(free if free and j%5 else v)
            trace.append(g.label(act));return act,None
        out=dict(inp=inp,log=log)
        try:
            f=reveal(p,log,pick);b=f['board']
            if pick!=S:
                card=b['hand'][-1]
                assert catalog.setdefault(pick,card)==card
            if pick==X:
                base=dict(board=copy.deepcopy(b));base['board']['hand'].pop()
                z=release(p,choose5.public(base,None),f,m,chooser);attacks[z['name']]+=1
            else:z=choose5.finish(p,m,f,chooser)
            steps[pick]+=len(trace);out['record']=z
        except (AssertionError,ValueError,IndexError,KeyError,StopIteration,TypeError)as e:
            t=traceback.extract_tb(e.__traceback__)[-1];fail[pick+'/'+t.name+'/'+str(t.lineno)]+=1
            out.update(error=traceback.format_exc()[-1800:],trace=trace)
            if sum(fail.values())<=6:print('fail',pick,t.name,t.lineno,t.line,str(e)[:145],flush=True)
        store(HERE2/tag/f'{j:05}.gz',out)
        if j%300==0:print(j,sum(fail.values()),now(),flush=True)
    p.close();m.close()
    assert domain==set(catalog)
    store(HERE2/f'{tag}.json',dict(src=hashfile(HOME/'afterforge2.py'),at=now(),count=n,ver='nx32',cards=catalog,
           counts=counts,steps=steps,blade=attacks,fail=fail))
    print(n,sum(steps.values()),fail.most_common(8),min(counts.values()),len(attacks),now(),flush=True)
if __name__=='__main__':run(sys.argv[1],*map(int,sys.argv[2:]))
