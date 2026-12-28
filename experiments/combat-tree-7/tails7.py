"""Post-hoc marginal PMFs for the joint policy. No new old-tree rollout. Unfinished mass remains explicit."""
from audit7 import *
from functools import lru_cache
def mix(c,d,weighted):
    u=defaultdict(F)
    for p,w in weighted:
        for fee,prob in p.items():u[fee+c]+=F(w,d)*prob
    assert sum(u.values())==1 and all(v>0 for v in u.values())
    return dict(u)
def from_graph(rows):
    @lru_cache(None)
    def read(i):
        if not i:return {0:F(1)}
        x=rows[i-1];assert i==x[0]
        return mix(x[4],x[5],((read(y),w)for y,w in zip(x[6::2],x[7::2])))
    result=read(1);read.cache_clear();return result
def committed(p6,p,rd,src,s,v,b,m,arm,h):
    if src==6:
        stats,y,keys,graph=verify6.attest(p6,rd.p,rd.r,s,R6PLAN,arm,v['J'][-1])
        c,d,law=rd.segment(tuple(s),path(y['T'][0]))
        @lru_cache(None)
        def tree(k):
            i,t,s=k
            if won(s):return {0:F(1)}
            a,fee,turn,chance=graph[k]
            return mix(fee,sum(chance.values()),((tree((i-1,t-turn,u)),w)for u,w in chance.items()))
        out=mix(c,d,((tree(keys[u]),w)for u,w in law.items()))
        tree.cache_clear();return out
    assert src==1
    j=v['J7'][-1];z=exact_low()
    y=game(p,rd.r,0,z,b,m,3,s=s,turn=j[4]);q=y['J7'][-1]
    assert j[1:5]+j[6:24]==q[1:5]+q[6:24]
    x=Read(rd,y,True);k0=j[19],j[20],tuple(s)
    x.upper(k0)
    @lru_cache(None)
    def dive(k):
        i,t,s=k
        if won(s):return {0:F(1)}
        a,fee,turn,d,law=x.graph[k]
        return mix(fee,d,((dive((i-1,t-turn,u)),w)for u,w in law.items()))
    out=dive(k0);dive.cache_clear();x.finish();return out
def avg(law):return sum(p*k for k,p in law.items())
def quant(law,num):
    c=F()
    for k,p in sorted(law.items()):
        c+=p
        if c>=F(num,100):return k
    raise AssertionError()
def tail(law,t):return sum((p for k,p in law.items()if k>=t),F())
def assess():
    lock();rs=past('pool.gz');cases=get('value/tasks.gz')['cases']
    out=[];marginal=[];memo=Counter()
    with ref()as alt,pilot.serve('c')as p6,serve('g')as p:
        for v in tab('CONDITIONAL.csv'):
            arm,typ=v['name'].split('-')
            if typ!='D':continue
            ix=int(v['ix']);src=int(v['source']);x=cases[v['case']];r=rs[x['i']];h=x['h']
            pair=get(f'transfer/{ix}.gz')['games']
            original=pair[arm+'-B'];recent=pair[v['name']]
            old_paid=sum(y[3]for y in original['T'][h:]);new_paid=sum(y[3]for y in recent['T'][h:])
            assert old_paid-new_paid==int(v['paid'])
            new=committed(p6,p,Reader(alt,r),src,x['s'],recent,x['b'],x['m'],arm,h)
            assert avg(new)==F(v['new']) and new_paid in new
            q=get('value/'+v['cap']+'/'+v['case']+'.gz')
            prev=from_graph(q['graph']['GF'])if v['resolved']else None
            if prev:assert avg(prev)==F(v['resolved'])and old_paid in prev
            row=dict(ix=ix,arm=arm,enc=v['enc'],source=src,known=int(bool(prev)),old_seen=old_paid,
                new_seen=new_paid,old=''if not prev else str(avg(prev)),new=str(avg(new)),old_p95='',new_p95=quant(new,95),
                old_worst='',new_worst=max(new),dominates='',peak_excess='',threshold='')
            if prev:
                extra,t=max((tail(new,t)-tail(prev,t),t)for t in set(new)|set(prev)|{0})
                row.update(old_p95=quant(prev,95),old_worst=max(prev),dominates=int(extra==0),peak_excess=str(extra),threshold=t if extra else '')
                memo['closed']+=1;memo['dominates']+=int(extra==0)
                memo['worse_max']+=int(max(new)>max(prev));memo['worse_95']+=int(quant(new,95)>quant(prev,95))
            for name,law in [('B',prev),('D',new)]:
                if not law:continue
                for loss,prob in sorted(law.items()):
                    marginal.append(dict(ix=ix,arm=arm,rule=name,paid=loss,mass=str(prob),tail=str(tail(law,loss))))
            memo['calls']+=1;out.append(row)
    assert memo['closed']==60 and memo['calls']==61
    table('TAIL.csv',out);table('MASS.csv',marginal)
    memo['atoms']=len(marginal)
    save('check/tails.json',memo);print(memo)
if __name__=='__main__':assess()
