"""Tests of explicit exhaust choices and compound generation after commitment."""
from acid5 import *
from signal5 import strip
def pact_inputs(n):
    seeds=iter(itertools.islice(masters('development'),770,9300))
    for j in range(n):
        for enc in [IDS[0],IDS[4],IDS[7],'FUZZY_WURM_CRAWLER_WEAK']:
            for cards in [['BurningPact'],['FeelNoPainCard'],['BurningPact','FeelNoPainCard','BattleTrance','Headbutt'],['BurningPact','AshenStrike','Impervious','FeelNoPainCard']]:
                yield cards[0],dict(seed=seed(next(seeds),0,0),init=True,control=dict(enc=enc,add=[[c,j%2]for c in cards]))
def fuel(name,n,g,s,v,k,a,rng):
    if n%3:
        for q in v:
            if 0<q<=64 and g.data[(q-1)//4][0]==78:return q
        for q in v:
            if 0<q<=64 and g.data[(q-1)//4][0]==77:return q
    return a
def enter(p,inp,use):
    f,a,y,extra=open_acid(p,inp,use)
    g=public(y,None);g['triple']=True
    cards=read(J/'generated/oa1/catalog.gz')['table']
    for c in extra:assert val0(c)==val0(cards[c['kind']])
    return g,dict(inp=inp,first=a,at_root=sha(raw(f)),given=[c['kind']for c in extra],after=sha(raw(y)))
def rollout(p,m,g,chooser):
    def relay(**args):return p(**args)if 'actions'in args else [g]
    return play(relay,m,{},chooser)
def matches(ver,tag,n):
    p=Probe('g3');m=Machine(ver);rng=random.Random(65892);bad=Counter();steps=0;hits=Counter()
    for i in range(n):
        g,frame=enter(p,prefix(32570),True)
        moves=[]
        def choose(g,s,m,v,j):
            if i%3!=1:
                for a in v:
                    if 0<a<=64 and g.data[(a-1)//4][0]==(78 if i%3==0 else 77):break
                else:a=rng.choice(v)
            else:a=rng.choice(v)
            moves.append(g.label(a));return a,None
        try:
            z=rollout(p,m,g,choose);hits.update(moves);steps+=len(moves)
        except (ValueError,AssertionError,IndexError,KeyError)as e:
            err=traceback.extract_tb(e.__traceback__)[-1];name=f'{err.name}/{err.lineno}';bad[name]+=1
            z=dict(error=name,line=err.line,detail=str(e)[:1400],moves=moves)
            if sum(bad.values())<=5:print(i,name,err.line[:88],str(e)[:90],flush=True)
        store(f'generated/{tag}/{i:04}.gz',dict(root=frame,out=z))
        if i%200==0:print(i,sum(bad.values()),now(),flush=True)
    p.close();m.close()
    print(n,steps,bad,now(),flush=True)
    store(f'generated/{tag}.json',dict(backend=ver,count=n,actions=hits,bad=bad,at=now()))
def policy(ver,tag):
    for key in ['diff','generated']:assert not read(J/f'{key}/{tag}.json')['bad']
    for use in [False,True]:
        def go():
            lab=Probe('g3');m=Machine(ver);a=stamp(m)
            try:
                g,frame=enter(lab,prefix(32570),use)
                z=rollout(lab,m,g,wider);b=stamp(m)
            finally:m.close();lab.close()
            return frame,z,dict(cpu=b[1]-a[1],wall=b[0]-a[0],peak=b[2]),g
        frame,z,t,g=go();fr,y,u,_=go()
        assert frame==fr and strip(z)==strip(y)
        store(f'generated/live/{tag}/{int(use)}.gz',dict(anchor=frame,first=z,check=y,measure=t,review=u,at=now(),ver=ver))
        print(use,z['loss'],z['dead'],[q['label']for q in z['states']],t['wall']//1000000,now(),flush=True)
        series(ver,tag+str(int(use)),32570,g,range(1,6),9000000,320000)
if __name__=='__main__':
    ver,tag=sys.argv[2:4]
    if sys.argv[1]=='test':exercise(ver,tag,itertools.chain(pact_inputs(int(sys.argv[4])),sparse(6),regA(1)),fuel)
    if sys.argv[1]=='native':matches(ver,tag,int(sys.argv[4]))
    if sys.argv[1]=='live':policy(ver,tag)
