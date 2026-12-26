"""Three revealed cards, no option to skip an individual one. 
A declared action restriction, never dropping a physical card.
Invisible names in the restricted solver remain inert hand/bag/discard
occupants. Names are selected only after the irrevocable drink.
"""
from pactqa5 import *
import copy,functools
from resource5 import ram
from math5 import Game
from compare5 import play
from choose5 import public

@functools.lru_cache(None)
def book():
    return read(J/'generated/oa1/catalog.gz')
def cross():
    return itertools.product(*(book()['groups'][c]for c in ('Attack','Skill','Power')))
def mask(names,mode):
    a,s,p=names
    plain={4,5,6,11,12,13,23,24,26,29,38,48,50}
    skills={7,9,15,32,41}
    add={10,77,79,80,81,82,83,84,86,93,97}
    simple={8,78,87,88,89,90,91}
    if mode=='all'and p in {KINDS[k]for k in (100,101,102)}:
        cards=plain|skills|{100,101,102}
    elif mode=='all':
        cards=plain|skills|add|simple|{27,30,31,43,47,56,67,68,71,72,74}
        if a=='HowlFromBeyond':cards-={77,80,84}
        if a in ('BodySlam','Conflagration','TearAsunder','SwordBoomerang','Unrelenting','Stomp'):
            cards-=add
        if s in ('BurningPact','Brand','TrueGrit'):cards-={74}
    elif mode=='one':cards=plain
    elif mode=='bare':cards=set()
    else:raise ValueError(mode)
    return frozenset(c for c in names if c not in {KINDS[k]for k in cards})
def dummy():
    return dict(book()['table']['InfernalBlade'],cost_modifiers=[],cost=1)
def project_frame(f,ignored,first):
    b=copy.deepcopy(f['board']);masked=dummy()
    def cover(v):
        if v['kind']in ignored:return dict(masked,target=v['target'])
        return v
    for zone in ('hand','top','bottom','play','exhaust','discard'):
        b[zone]=list(map(cover,b[zone]))
    b['bag']=[[cover(v),n]for v,n in b['bag']]
    if b['choice']:
        for item in b['choice']['options']:item[2]=cover(item[2])
    y=dict(f,board=b)
    if first:
        y['deck']=[masked if v['kind']=='InfernalBlade'else v for v in keys(b)];y['triple']=True;y['open_generation']=True
    return y
def base(k=32570):
    f=real(k);b=copy.deepcopy(f['board'])
    assert b['potions']==['OrobicAcid']and len(b['hand'])==5 and b['relics']==[['BurningBlood',None],['WingedBoots',None]]
    b['potions']=[]
    return dict(board=b)
def branch(row,names,mode):
    b=dict(row['board'],hand=row['board']['hand']+[book()['table'][c]for c in names])
    return project_frame(dict(board=b),mask(names,mode),True)
def signature(g):
    return sha(raw([g.code,list(map(str,g.init))]))
def catalog():
    # Account for every physical grant, then coalesce by actual search input.
    x=base();tot=Counter();groups={}
    for names in cross():
        y=branch(x,names,'all')
        g=Game(y);z=signature(g);ignored=mask(names,'all')
        tot[len(ignored)]+=1
        groups.setdefault(z,[]).append(names)
    assert sum(tot.values())==16038
    print(tot,len(groups),now(),flush=True)
    return groups

def after(p,m,inp,chooser,mode):
    f,a,y,extra=open_acid(p,inp,True);names=[v['kind']for v in extra]
    for v in extra:assert val0(v)==val0(book()['table'][v['kind']])
    ignored=mask(names,mode)
    converted=project_frame(y,ignored,True)
    log=[sha(raw(y))]
    assert signature(Game(converted))==signature(Game(branch(dict(board=dict(f['board'],potions=[])),names,mode)))
    def relay(**kwargs):
        if 'actions'not in kwargs:return [converted]
        u=p(**kwargs)[0];log.append(sha(raw(u)))
        return [project_frame(u,ignored,False)if 'board'in u and u['board']else u]
    z=play(relay,m,{},chooser)
    return dict(inp=inp,action=a,root=sha(raw(f)),revealed=names,ignore=sorted(ignored),public=log,session=z)
def exercise_three(ver,tag,n,offset):
    p=Probe('g3');m=Machine(ver);r=random.Random(6580)
    ids=iter(itertools.islice(masters('development'),offset,offset+n));bad=Counter()
    actions=Counter();seen=Counter();support=Counter();timing=Counter()
    for j in range(n):
        if j%100==0:print(j,bad.most_common(3),now(),flush=True)
        inp=control(seed(next(ids),0,0));state=[];mode='all'if j%16 else 'bare'
        def choose(g,s,m,v,i):
            if i==0 or j%3:
                w=[k for k in v if 88<=k<=90 or 0<k<=64 and (k-1)//4+1 in [x for x in (s[144],s[145])if x]]
                if w:return r.choice(w),None
            return r.choice(v),None
        def drive(*args):
            k,d=choose(*args);state.append(args[0].label(k));return k,d
        try:
            a=after(p,m,inp,drive,mode)
            z=a['session'];actions.update(state);seen.update(a['revealed']);support[len(a['ignore'])]+=1
            if j%11==0:
                q=iter(x['action']for x in z['states'])
                row=after(p,m,inp,lambda *args:(next(q),None),mode);assert a==row
        except (ValueError,AssertionError,KeyError,TypeError,IndexError,StopIteration,OverflowError)as ex:
            u=traceback.extract_tb(ex.__traceback__)[-1];key=f'{u.name}/{u.lineno}';bad[key]+=1
            _,_,_,extra=open_acid(p,inp,True)
            a=dict(inp=inp,names=[v['kind']for v in extra],error=key,line=u.line,detail=str(ex)[:1600],moves=state)
            if sum(bad.values())<8:print(j,a['names'],key,u.line[:80],str(ex)[:138],flush=True)
        store(f'generated/triples/{tag}/{j:05}.gz',a)
    p.close();m.close()
    store(f'generated/triples/{tag}.json',dict(ver=ver,count=n,actions=actions,bad=bad,seen=seen,support=support,at=now(),offset=offset))
    print(n,sum(actions.values()),bad.most_common(10),support,len(seen),now(),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='catalog':catalog()
    if sys.argv[1]=='test':exercise_three(*sys.argv[2:4],*map(int,sys.argv[4:]))
