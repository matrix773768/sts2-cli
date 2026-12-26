"""Mechanism tests, single-step fanout and within-state cost controls."""
from wide1 import *
def control(s,i,add):
    return dict(seed=seed(s,i,0),init=True,control=dict(enc=i if type(i)==str else IDS[i],add=[[k.rstrip('+'),int(k.endswith('+'))]for k in add]))
def case(s,i,add):return control(s,i,add)if type(i)==int else dict(seed=seed(s,0,0),init=True,control=dict(enc=i,add=[[k.rstrip('+'),int(k.endswith('+'))]for k in add]))
def stress(n):
    q=Probe('g3');machines=[Wide(x)for x in ('w4','w8','ws')]
    results=[]
    for ix,s in enumerate(pool1('diag')[:n]):
        i=(0,4,7,19)[ix%4]
        for a,add in enumerate([[],['ShrugItOff'],['Bloodletting'],['ShrugItOff','Bloodletting']]):
            f,=q(**case(s,i,add));g=Game(f);assert g.x[18]==3
            line=dict(s=s,i=i,cell=a,add=add,hp=g.hp,t=2,limit=1400000,root=sha(raw(f)),runs={})
            for j in ([0,1,2]if ix%2==0 else [1,0,2]):
                m=machines[j];start=time.perf_counter_ns();c0=meter(m.p)[0]
                result=m.solve(g,g.init,2,3,1400000,90000)
                line['runs'][m.d.name]=dict(wall=time.perf_counter_ns()-start,cpu=meter(m.p)[0]-c0,**result)
            valid=[x for x in line['runs'].values()if 'act'in x]
            assert len({(r['lo'],r['up'],r['act'],r['nodes'],r['edges'],r['memo'])for r in valid})<=1
            results.append(line)
        print(ix,i,[(r['runs']['ws'].get('nodes'),r['runs']['w8'].get('stop'))for r in results[-4:]],flush=True)
    for x in machines:x.close()
    q.close();put1(f'stress/{n}.gz',results)
FAMILIES={
    'hits':['TwinStrike','Dismantle','Bash'],
    'draw':['ShrugItOff','Bloodletting','PommelStrike'],
    'exhaust':['BurningPact','FeelNoPainCard','Impervious'],
    'order':['Headbutt','Salvo','ShrugItOff'],
    'singleR':['ShrugItOff'],'singleB':['Bloodletting']}
def route(x):
    b=x['board']
    return dict(hand=[c['kind']for c in b['hand']],energy=b['energy'],bag=sum(v for _,v in b['bag']),
            top=len(b['top']),discard=len(b['discard']),exhaust=len(b['exhaust']),powers=b['powers'])
def diagnose(lab,other,m,inp,priority,first,rng):
    # For a reachable subset, restart at each physical prefix and exercise every legal class.
    tape=[];fan=[];facts=[];seen=Counter()
    def hook(f,g,s,m,acts):
        if not first:return
        b=f['board'];r=route(f);facts.append(r)
        if len(tape)>9 and (not b['choice']and not b['top']and b['energy']!=0):return
        for a,idx in acts.items():
            seq=other(**inp,actions=tape+[idx]);nf=seq[-1]
            assert check.history(seq[-2],inp)==f if not tape else seq[-2]==f
            assert nf['index']==idx
            y,paid,w,d=check.audit_edge(g,s,a,m,b['hp'],nf)
            cost,draw,turn,total,branches=m.step(g,s,a)
            assert sum(v for v,_ in branches)==total and total>0 and all(v>0 for v,_ in branches)
            fan.append([len(tape),a,idx,paid,w,d,draw,total,len(branches),sha(raw(nf))])
            if not r['energy'] and a and a<65:seen['free']+=1
            if r['top']:seen['visible_top']+=1
            if 'board'not in nf and a and a<65:seen['terminal_card']+=1
            if b['choice']:seen['choice']+=1
            if draw>r['bag']and not turn:seen['immediate_shuffle']+=1
    def choose(g,s,m,v,j):
        if not first and rng.random()<0.25:return rng.choice(v),None
        if 0 not in v:return rng.choice(v),None
        for k in priority:
            opts=[a for a in v if 1<=a<=64 and g.data[(a-1)//4][0]==math5.KINDS.index(k.rstrip('+'))]
            if opts:return rng.choice(opts),None
        return rng.choice([a for a in v if a] or v),None
    def call(**kw):
        if 'actions'in kw:tape.extend(kw['actions'])
        return lab(**kw)
    row=walk(call,m,inp,choose,step_hook=hook)
    return dict(course=row,fan=fan,facts=facts,counts=seen)
def tests(label,n):
    seeds=iter(pool1('diag')[80:800]);lab=Probe('g3');other=Probe('g3');m=Wide('w4');rng=random.Random(4824)
    rows=[];t=time.monotonic()
    for family,add in FAMILIES.items():
        for j in range(n):
            i=(0,4,7,19,'FUZZY_WURM_CRAWLER_WEAK')[j%5]
            s=next(seeds);inp=case(s,i,[k+'+'*(j%2)for k in add])
            if family in ('draw','singleR') and j%3==0:inp['control']['remove']=[1,0]
            item=dict(s=s,family=family,inp=inp)
            try:
                item.update(diagnose(lab,other,m,inp,add[::-1]if family=='exhaust'else add,j<5,rng))
                if j<2:item.update(planned=walk(lab,m,inp))
            except Exception:
                item.update(error=traceback.format_exc()[-1200:]);print(item['error'],flush=True)
                if m.p.poll()!=None:raise
            rows.append(item)
        print(family,len(rows),sum(len(r.get('fan',[]))for r in rows),sum('error'in r for r in rows),flush=True)
    for x in (lab,other,m):x.close()
    put1(f'qa/{label}.gz',dict(rows=rows,seconds=time.monotonic()-t,source=newpieces()))
if __name__=='__main__':
    if sys.argv[1]=='stress':stress(int(sys.argv[2]))
    else:tests(sys.argv[1],int(sys.argv[2]))
