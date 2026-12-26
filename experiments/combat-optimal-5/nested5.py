"""Skill Potion -> Infernal Blade -> random attack. Extended development
only. Require immediate release, allow a fully adaptive suffix. The attack
is random, never the best of 33. Previous skill evidence is immutable."""
from skillplus5 import *
from compare5 import play as do_play
from signal5 import strip
import evidence5
from fractions import Fraction as F
from functools import lru_cache
import itertools,copy,random
SRC=HERE
DST=J/'generated/nested'
@lru_cache(None)
def offers():return choose5.static_cards('AttackPotion')
@lru_cache(None)
def row(k):return read(SRC/f'live/{k}.gz')['root']
def template(frame,nm):
    f=choose5.public(frame,offers()[nm])
    f['board']['exhaust']=[choose5.static_cards('SkillPotion')['InfernalBlade']]
    return f
def make(frame,nm):
    f=template(frame,nm)
    g=Game(f)
    x=list(g.init)
    if g.x[75]:x[78]=2
    g.init=tuple(x)
    return g
def release(p,root,frame,m,agent):
    d=frame['detail']
    [a]=[j for j,t in enumerate(d)if t.startswith('PlayCard') and frame['board']['hand'][int(re.findall(r'\d+',t)[0])]['kind']=='InfernalBlade']
    f=p(actions=[a])[0];b=f['board']
    assert not f['paid']and len(b['exhaust'])==1 and b['exhaust'][0]['kind']=='InfernalBlade'
    name=b['hand'][-1]['kind'];g=make(root,name)
    g.maxhp=b['max_hp'];s=g.init
    assert name in offers()and b['hand']==template(root,name)['board']['hand']
    record=[];hp=b['hp'];loss=0
    while s is not None:
        v=compare(g,s,m,f);act,q=agent(g,s,m,sorted(v),len(record))
        j=v[act];next_f=p(actions=[j])[0]
        y,paid,w,den=audit_edge(g,s,act,m,hp,next_f)
        record.append(dict(before=sha(raw(f)),tap=j,label=g.label(act),n=w,d=den,loss=paid,quote=q))
        hp-=paid;loss+=paid;s=y;f=next_f
        assert len(record)<180
    return dict(expose=a,name=name,loss=loss,dead=int(hp==0),trace=record,end=sha(raw(f)))
def test(tag,ver,n,off):
    p=Probe('g3');m=Machine(ver);r=random.Random(16273)
    moves=0;bad=Counter();counts=Counter();seen=0
    seeds=iter(itertools.islice(masters('development'),off,None))
    cards=real(19913)['deck'][11:];kind='SkillPotion'
    for j in range(n):
        slot=j%3
        ctrl=dict(enc=['SHRINKER_BEETLE_WEAK','FUZZY_WURM_CRAWLER_WEAK',IDS[7]][slot],potions=[kind],add=[])
        if not slot:ctrl.update(potions=['BlessingOfTheForge',kind],add=[[c['kind'],c['level']]for c in cards],upgrade=[1])
        inp=dict(init=True,seed=seed(next(seeds),0,0),control=ctrl)
        root,log=choose5.begin(p,inp,kind,''if slot else 'forge')
        if 'InfernalBlade'not in log['names']:continue
        seen+=1
        def jitter(g,s,m,v,k):
            free=[a for a in v if a>=88]
            return r.choice(free if free and j%3==0 else v),None
        try:
            f=choose5.commit(p,m,root,log,kind,choose5.static_cards(kind),'InfernalBlade')
            card=release(p,root,f,m,jitter)
            counts[card['name']]+=1;moves+=len(card['trace'])
        except (AssertionError,ValueError,KeyError,IndexError,StopIteration,TypeError)as ex:
            t=traceback.extract_tb(ex.__traceback__)[-1]
            bad[t.name+'/'+str(t.lineno)]+=1
            card=dict(issue=traceback.format_exc()[-1200:])
            if sum(bad.values())<=4:print(t.name,t.lineno,t.line,str(ex)[:110],flush=True)
        store(DST/f'{tag}/{j:05}.gz',dict(inp=inp,exposed=log,result=card))
        if seen%100==0:print(j,seen,moves,sum(bad.values()),len(counts),now(),flush=True)
    p.close();m.close()
    print(n,seen,moves,bad,len(counts),now(),flush=True)
    store(DST/f'{tag}.json',dict(ver=ver,n=n,seen=seen,off=off,moves=moves,bad=bad,hist=counts,at=now()))
if __name__=='__main__':
    if sys.argv[1]=='test':test(*sys.argv[2:4],*map(int,sys.argv[4:]))
