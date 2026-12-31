"""Bellman residuals over each comparator's occupancy, reaching the next reveal."""
from bridge import *
from statistics import mean
def contrasts():
    cases=rows(W/'bridge-CHANGE.csv')
    part=rows(W/'bridge-PART.csv')
    arms=modes.split(',')[1:]
    def key(x):return (int(x['i']),int(x['a']),x['src']+'@'+x['h'])
    def k(r):return (int(r['i']),int(r['a']),r['name']+'@'+r['h'])
    totals={k(r):float(r['J']) for r in rows(D/'TRANSFER.csv')}
    parts=collections.defaultdict(list);rec=collections.defaultdict(list)
    for r in part:parts[key(r)].append(r)
    for r in cases:rec[key(r)].append(r)
    sets=[];summ=[]
    fields='mass improve worsen pos neg tail_left tail_right'.split()
    for arm in arms:
        for i,a in grid:
            block=rec[i,a,arm];p=parts[i,a,arm]
            assert len(block)==len(roots(i,a))
            for side,b in [('Jold',arm),('Jnew','F21@12')]:
                assert abs(mean(float(r[side])for r in block)-totals[i,a,b])<1e-8
            dct=dict(arm=arm,i=i,a=a)
            dct.update({s:mean(float(r[s])for r in block)for s in ['Jold','Jnew','delta','visits','turns','tail_old','tail_new']})
            dct.update({s:sum(float(r[s])for r in p)/len(block)for s in fields})
            for z,num in [('cat',4),('seg',3)]:
                for j in range(num):
                    gain=sum(float(r['improve'])-float(r['worsen'])for r in p if int(r[z])==j)
                    dct[z+str(j)]=gain/len(block)
                assert abs(sum(dct[z+str(j)]for j in range(num))-dct['delta'])<1e-8
            sets.append(dct)
        sel=[r for r in sets if r['arm']==arm]
        drop=sorted((mean(r['delta']for r in sel if r['i']==i),i)for i in range(1,6))
        info=dict(arm=arm,best_group=drop[-1][1],drop=sum(x for x,i in drop[:-1])/4)
        info.update({s:mean(r[s]for r in sel)for s in dct if s not in ('i','a','arm')})
        print(arm,[(s,round(info[s],5)) for s in ('improve','worsen','delta','drop','mass','tail_left','tail_right')],[(i,round(x,4))for x,i in drop])
        summ.append(info)
    save(D/'SWITCH.csv',sets)
    save(D/'CONTRASTS.csv',summ)
    top=rows(W/'bridge-SWAP.csv')
    sign=collections.defaultdict(list)
    for r in top:
        if r['weighted']=='true'and r['rank']=='0':
            sign[(key(r)[2],r['i'],r['cat'],r['good'])].append(r)
    compact=[max(v,key=lambda r:abs(float(r['gain'])))for v in sign.values()]
    save(D/'EXAMPLES.csv',compact)
    for r in compact:
        if r['src']=='U21'and r['good']=='true'and r['cat']in('1','2'):
            print(*(r[x]for x in 'i a start cat t hp hand bag x xpaid y ypaid'.split()),*[round(float(r[x]),4)for x in ('reach','xfuture','yfuture','gain')])
if __name__=='__main__':contrasts()
