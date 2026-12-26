"""Independent checks and short-horizon policy on the 5-slot game.
A lower bound on total loss in the restricted game is a horizon optimum.
The tie-break heuristic has no bound beyond that horizon."""
from rat5 import *
from resource5 import ram
import time
def swarm(s):return sum(r.life>0 for r in s.pack)
def state_id(s):return [list(map(tuple,s.pack)),*s[1:]]
def decode(x):return Turn(tuple(Rodent(*r)for r in x[0]),*(tuple(v)for v in x[1:4]),*x[4:])
def finish_cost(s):
    # Minimize integer HP loss, with a secondary public battlefield score.
    if not swarm(s):return (0,0)
    danger=sum(5*r.life-7*r.vuln-9*r.weak+(120 if r.move==3 else 0)+76 for r in s.pack if r.life)
    return (cost(s),danger-11*s.fast-20*int(not s.attacked))
def turns(s,t):
    paths={s:()};todo=[s];states=0
    while todo:
        x=todo.pop();states+=1
        if not swarm(x):continue
        for a in legal(x,t):
            if a==END:continue
            w=play_card(x,t,a)
            if w not in paths:paths[w]=paths[x]+(a,);todo.append(w)
    return paths
def immediate(s,t,mode=0):
    q=turns(s,t)
    def key(p):
        score,pressure=finish_cost(p)
        return ((score*50+pressure,score) if mode else (score,pressure),q[p])
    p=min(q,key=key)
    return q[p]+((END,)if swarm(p)else ()),dict(score=finish_cost(p),visited=len(q))
def future_loss(s,t):
    count=0
    @lru_cache(None)
    def best(x):
        nonlocal count
        count+=1
        low=cost(x)
        if not low:return 0
        for a in legal(x,t):
            if a==END:continue
            lo=best(play_card(x,t,a))
            if not lo:return 0
            low=min(low,lo)
        return low
    y=advance(s,t)
    outcomes=enemy(s.pack);cards=draws(y.bag,y.bin)
    val=Fraction();cases=Counter();samples=0
    for p,u in outcomes:
        for h,b,r,v in cards:
            # Only the current hand can be played before this horizon ends.
            q=best(y._replace(pack=p,hand=h,bag=(),bin=()))
            val+=u*v*q;cases[q]+=u*v;samples+=1
        best.cache_clear()
    assert sum(cases.values())==1
    return val,dict(states=count,branches=samples,hist={str(i):str(c)for i,c in sorted(cases.items())})
def independent_loss(s,t):
    # Check at the individual-card level, without the transition reducer.
    attack=[incoming(x)for x in s.pack]
    # The only reductions in terminal damage are block, a kill and Weak.
    data=tuple((x.life,x.vuln,x.weak,x.move)for x in s.pack)
    cards=tuple(k for k in s.hand if k not in [3,6,11])
    def play(hand,energy,foes,fast,guard):
        out=max(0,sum((9,7,0,0)[phase]*(3 if weak else 4)//4 for hp,vul,weak,phase in foes if hp)-guard)
        if not out:return 0
        for ix,k in enumerate(hand):
            if energy<t.costs[k]:continue
            hand2=hand[:ix]+hand[ix+1:];e=energy-t.costs[k]
            b=guard+(t.defend[k]+(fast if k==1 else 0))*(3 if s.frail else 4)//4
            if k in (1,7):
                out=min(out,play(hand2,e,foes,fast+(4+2*t.level[k]if k==7 else 0),b))
            else:
                for j,(hp,v,weak,phase)in enumerate(foes):
                    if not hp:continue
                    for _ in range(1+(k==9)):
                        hp=max(0,hp-t.attack[k]*(3 if v else 2)//2)
                    if k in (5,10):v+=1+t.level[k]
                    if k==2:v+=2+t.level[k]
                    if k==5:weak+=1+t.level[k]
                    q=list(foes);q[j]=(hp,v,weak,phase)
                    out=min(out,play(hand2,e,tuple(q),fast,b))
            if not out:break
        return out
    return play(cards,s.energy,data,s.fast,s.block)
def two(tag):
    s,t=start(real(21234))
    all_paths=turns(s,t);ordered=sorted(all_paths,key=lambda x:(finish_cost(x),all_paths[x]))
    best=Fraction(999);results=[];wall=time.perf_counter();cpu=time.process_time()
    for i,x in enumerate(ordered):
        price,shade=finish_cost(x)
        row=dict(index=i,taps=all_paths[x],hp=price,tie=shade)
        if price>best:
            results.append(dict(row,prune=True));continue
        d=J/f'rat/{tag}/price-{i}.json'
        if not d.exists():
            start_t=time.process_time()
            loss,info=future_loss(x,t)if swarm(x)else(Fraction(),{})
            store(d,dict(row,tail=str(loss),detail=info,total=str(loss+price),cpu=time.process_time()-start_t))
        entry=read(d);assert entry['hp']==price
        results.append(entry)
        best=min(best,Fraction(entry['total']))
        print(i,entry['hp'],entry['total'],entry['cpu'],now(),flush=True)
    win=min((q for q in results if not q.get('prune')),key=lambda q:(Fraction(q['total']),q['tie'],q['index']))
    print(len(results),win,now(),flush=True)
    store(f'rat/{tag}/summary.json',dict(chosen=win,all=results,cpu=time.process_time()-cpu,wall=time.perf_counter()-wall,at=now()))
def run(tag,mode):
    def one():
        lab=Probe('g3');pending=[];snap=stamp_lite()
        def decide(s,t,moves,i):
            if pending:return pending.pop(0),None
            plan,q=immediate(s,t,mode)
            pending.extend(plan[1:])
            return plan[0],q
        try:z=run_swarm(lab,prefix(21234),decide);a=stamp_lite()
        finally:lab.close()
        assert not pending
        return z,dict(cpu=a[0]-snap[0],wall=a[1]-snap[1])
    x,a=one();y,b=one();assert x==y
    print(mode,x['loss'],x['dead'],len(x['events']),[v['a']for v in x['events']],now(),flush=True)
    store(f'rat/{tag}/live-{mode}.gz',dict(run=x,cold=y,first=a,review=b,at=now()))
def stamp_lite():return time.process_time_ns(),time.perf_counter_ns()
if __name__=='__main__':
    tag=sys.argv[2]
    if sys.argv[1]=='one':
        for mode in [0,1]:run(tag,mode)
    if sys.argv[1]=='two':two(tag)
