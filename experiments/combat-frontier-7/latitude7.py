"""Offline diagnostic of the influence of budgeting, at unmodified Plan roots.
Frozen rule and ticket counts. Reuse measured finalists for their original quotes.
For unquoted finalists use post-decision full-menu observations with those tickets."""
from scores7 import *
from itertools import combinations
import hint7 as h
import clock7

def market(a,d,probes,words):
    C=a['steps'][0]['values']
    R=dict(zip(a['steps'][1]['job']['indices'],a['steps'][1]['values']))
    j=a['base'];eligible=[i for i,y in enumerate(a['prior'])if y is not None]
    old=a['pick'];committed=a['reason']=='contest'
    start={0,j}
    menus=list(combinations([i for i in eligible if i not in start],min(len(eligible),3)-len(start)))
    def amounts(keep):
        output={}
        for i in eligible:
            values=[]
            for m in range(2):
                z=probes[m]
                if keep and committed and i in a['focus']:z=a['steps'][m+2]
                values.append(z['values'][z['job']['indices'].index(i)])
            if None not in values:
                v=.15*C[i]+.25*R[i]+.3*values[0]+.3*values[1]
                output[i]=v
                if keep and committed and i in a['focus']:assert abs(a['values'][i]-v)<.00000001
        return output
    current=amounts(True);new=amounts(False)
    first=d['first']
    def evaluate(m,price):
        gate,ids,u=m
        if not gate or not start<=price.keys():return j
        best=max(sorted(ids & price.keys()),key=lambda i:round(price[i],5))
        if round(price[best]-price[0],5)<=.3:return 0
        if best and j!=best and price[best]<price[j]+.35:return j
        return best
    actual=committed,set(a['focus']),{}
    assert evaluate(actual,current)==old
    slate=[(True,start|set(subset),{})for subset in menus]
    outcomes=set(evaluate(m,current)for m in slate)
    feasible=outcomes|{j}
    assert old in feasible
    # At fixed gate, only a change of membership can affect the choice.
    possible=outcomes if committed else {j}
    first_change=lambda i:int(words[i][0]!=words[old][0])
    def impact(m):
        picked=evaluate(m,current)
        return int(picked!=old),first_change(picked),picked,int(evaluate(m,new)!=picked)
    off=impact(h.effect(a,first,{}))
    def method(k,mode):
        predictions={}
        for key in a['windows']:
            i=int(key);board=first[i]['boundary']
            state,_=h.stocks(board,mode)
            predictions[i]=h.s.schedule(*state,2,.13,k)
        return h.effect(a,first,predictions)
    multi=impact(method(h.ORIGINAL,True))
    alternate=[impact(method(h.ORIGINAL+i*81371,False))for i in range(1,9)]
    def listStr(t):return '.'.join(map(str,sorted(t)))
    numer=sum(evaluate(m,current)!=evaluate(m,new)for m in slate)
    return dict(n=len(eligible),quotes=len(current),gate=int(committed),short=listStr(a['focus']),base=j,live=old,
        menus=len(menus),fixedGate=int(len(possible)>1),fixedFirst=int(any(map(first_change,possible))),
        free=int(len(feasible)>1),first=int(any(map(first_change,feasible))),
        reachable=listStr(feasible),sameGate=listStr(possible),off=off[2],offMove=off[0],offFirst=off[1],
        hits=multi[2],hitsMove=multi[0],hitsFirst=multi[1],salts=sum(x[0]for x in alternate),saltFirst=sum(x[1]for x in alternate),
        saltPicks=listStr([x[2] for x in alternate]),floatMenus=numer,floatS=off[3]+multi[3]+sum(x[3]for x in alternate),
        floatHere=int(evaluate(actual,new)!=old))
def main(folder):
    pilot=folder=='shadowPilot'
    assert pilot or folder=='shadowOne'
    check=load(H/'jobs'/(folder+'.json'))
    if not pilot:
        assert load(H/'jobs'/'shadowCheck.json')['first']==folder
        look={(r['id'],int(r['step'])):r for r in read('READBACK')}
    h.s.build=h.build
    rows=[]
    for n,k in enumerate(check['cases']):
        p=k+'.gz'
        a=load(W/folder/p)
        seen=load(W/'readPlanFinal'/p)
        z=load(W/'final/Plan'/p)
        original={l['step']:l for l in z['result']['world']['search_log']}
        for view,each in zip(seen['data'],a['rows'],strict=True):
            assert each['j']==view['j']
            l=original[each['j']]['f6']
            data=market(l['result7'],view,each['probes'],l['offer']['words'])
            if not pilot:
                q=look[k,each['j']]
                assert data['offMove']<=int(q['offbudget'])+int(q['offgate'])
                assert data['hitsMove']<=int(q['budget'])+int(q['gate'])
                assert data['salts']<=int(q['otherGate'])+int(q['otherBudget'])
            rows.append(dict(id=k,cell=z['case']['cell'],step=each['j'],**data))
        if n%24==0:
            h.expanded.cache_clear();h.s.reset()
            print(n,len(rows),flush=True)
            clock7.pulse('inspectLimits')
    print(Counter({k:sum(r[k]for r in rows)for k in rows[0]if type(rows[0][k])is int}))
    if not pilot:
        assert len(look)==len(rows)==1234
        table('LATITUDE',rows)
if __name__=='__main__':main(sys.argv[1])
