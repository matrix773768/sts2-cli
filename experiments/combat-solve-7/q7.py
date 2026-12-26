"""Independent opt-in Q. Only public ranks are transmitted to the plan."""
from lock7 import *
from integrate6 import SHIFTS,ranks
from fractions import Fraction as Fr
from math import comb
def ticket(n,triple):
    rem=list(range(1,n+1));i=0
    for j in triple:
        i=i*len(rem)+rem.index(j);rem.remove(j)
    return i
def unpack(n,i):
    a,k=divmod(i,(n-1)*(n-2));b,c=divmod(k,n-2)
    rem=list(range(1,n+1));return [rem.pop(j)for j in [a,b,c]]
def sample(n,seed):
    order=list(range(1,n+1))
    random.Random(seed).shuffle(order)
    return [ticket(n,order[j:j+3])for j in [0,3,6]]
def trial(tag):
    seeds=locked()['seeds']
    old=read(Z6/'integration/r2.gz')
    sub=[r for r in cases()if r['case']in old]+[r for r in chosen7()if r['case']in ('P18','P23')]
    data=actual(sub);allrows={}
    with worker7(tag)as u:
        for r in sub:
            key=r['case'];g=Game7(data[r['entry']]['f']);s=g.init;direct=bool(g.count[76])
            n=18 if g.pp else 33;d=n if direct else n*(n-1)*(n-2)
            u.shift=0
            if g.pp:
                a=next(a for a in u.menu(g,s)if ppdrink(s,a))
                vals={}
                for i in range(18):
                    ids=[65+(i+j)%18 for j in range(3)]
                    _,_,*t=map(int,u.call(g,'offer',s,a,*ids))
                    for j in range(4):
                        _,_,_,_,[(_,v)]=u.step(g,t,98+j)
                        k=ids[j]-64 if j<3 else 0
                        if k in vals:assert vals[k][1]==sha(raw(list(map(str,v))))
                        else:vals[k]=[u.plan(g,v,1)[0]['value'],sha(raw(list(map(str,v))))]
            else:vals=old[key]['q']
            cost={int(i):Fr(v[0])for i,v in vals.items()}
            def choose(i):
                return cost[i+1]if direct else min(cost[j]for j in [0,*unpack(n,i)])
            truth=sum(choose(i)for i in range(d))/d
            if not direct:
                ordered=sorted(min(cost[0],cost[j])for j in range(1,n+1))
                assert truth==sum(v*comb(n-i-1,2)for i,v in enumerate(ordered))/comb(n,3)
            if not g.pp:assert truth==Fr(old[key]['truth'])
            trials=[]
            for j,(seed,sh)in enumerate(zip(seeds,SHIFTS,strict=True)):
                fresh=sample(n,seed);packet=10**9+sum(v<<(16*p)for p,v in enumerate(fresh))
                for arm in (['Q','base']if j%2 else ['base','Q']):
                    if arm=='base':
                        group=ranks(d,3,0 if direct else sh);u.shift=0 if direct else sh
                    else:
                        group=ranks(d,3,0)if direct else fresh;u.shift=packet
                    estimate=sum(map(choose,group))/3
                    diversity=3 if direct else len({v for i in group for v in unpack(n,i)})
                    assert direct or arm!='Q'or diversity==9
                    t=clock2(u);q,rep=u.plan(g,s,1);tm=cost2(t,clock2(u))
                    if arm=='base'and not g.pp:
                        ref=old[key]['real'][0 if direct else j]
                        assert [q['path'],q['value'],q['edges'],q['generated']]==ref[1:5]
                    trials.append(dict(j=j,arm=arm,seed=seed,shift=u.shift,tickets=group,diversity=diversity,estimate=float(estimate),error=float(estimate-truth),q=q,**tm))
            def sig(q):return [q[k]for k in ('path','value','edges','expanded','truncated')]
            for z in reversed(trials):
                if direct:assert sig(z['q'])==sig(trials[0]['q'])
                if z['j']in (0,1):
                    u.shift=z['shift'];assert sig(u.plan(g,s,1)[0])==sig(z['q'])
            print(key,float(truth),[(arm,sum(abs(z['error'])for z in trials if z['arm']==arm)/11)for arm in ['base','Q']])
            allrows[key]=dict(d=d,vals=vals,truth=str(truth),direct=direct,trials=trials)
    save('q.gz',allrows)
if __name__=='__main__':trial('b1')
