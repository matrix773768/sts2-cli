"""Summaries of development runs. Never select the most fortunate internal stream."""
from hub7 import *
import numpy as np
from itertools import combinations
DEF='Wave0_2_0_6'
def raw(labels):
    return {(l,m):[x['r']for x in rows if x['r']['hard']]for l in labels.split(',')for m,rows in get(H/'perf'/(l+'.gz')).items()}
def start():
    q=raw('standard')
    refs={k[1]:{r['id']:r for r in a}for k,a in q.items()}
    refs[DEF]={r['id']:r for r in raw('swells')['swells',DEF]}
    return refs
def stats(label,arm,rows,refs):
    ids=[t['id']for t in rows];assert len(set(ids))==len(rows)
    def eq(vals):
        by=defaultdict(list)
        for row,d in zip(rows,vals,strict=True):by[row['cell']].append(d)
        assert len(by)==4
        return st.fmean(st.fmean(x)for x in by.values())
    assert len(set((r['cell'],r['donor'])for r in rows))==len(rows)
    tally=dict(panel=label,arm=arm,n=len(rows),donors=len(set(q['donor']for q in rows)),
          hp=sum(x['hp']for x in rows),wins=sum(x['win']for x in rows),
          equalHP=eq(q['hp']for q in rows),equalWins=eq(q['win']for q in rows),
          seconds=sum(x['ns']for x in rows)/1.e9)
    for k,g in refs.items():
        p=[g[j]for j in ids]
        for t in ('hp','win'):
            tally[t+'Vs'+k]=eq(a[t]-b[t]for a,b in zip(rows,p))
        tally['newVs'+k]=sum(x['win']>y['win']for x,y in zip(rows,p))
        tally['lostVs'+k]=sum(x['win']<y['win']for x,y in zip(rows,p))
    for k in ('walk','old','roots','multi','picks','switch','worlds','trials','traversed','leaves','timeout'):
        tally[k]=sum(x.get(k,0)for x in rows)
    return tally
def summarize(name,labels):
    refs=start()
    tab=[stats(k,m,r,refs)for (k,m),r in raw(labels).items()]
    table(name,tab)
    return tab
def pool(data):
    result=[]
    for name,multi in data.items():
        n=len(multi);assert n>=2
        comparisons=list(combinations(range(n),2))
        rows=list(zip(*multi,strict=True))
        refs=start()
        allrows=[stats('cross',name,run,refs)for run in multi]
        y=np.asarray([[x['hp']for x in row]for row in rows])
        w=y>0
        out=dict(method=name,k=n,n=len(rows),low=min(p['hpVsP']for p in allrows),high=max(p['hpVsP']for p in allrows),
            gap=st.fmean(p['hpVsP']for p in allrows),win=st.fmean(p['winVsP']for p in allrows),
            sd=st.pstdev(p['hpVsP']for p in allrows),meanSeconds=st.fmean(p['seconds']for p in allrows),
            different=int(sum(len(set(x['tape']for x in row))>1 for row in rows)),
            changed=int(np.sum(np.ptp(y,axis=1)>0)),flipped=int(np.sum(np.any(w,axis=1)&~np.all(w,axis=1))),
            meanHPChange=float(np.mean([np.mean(abs(y[:,i]-y[:,j]))for i,j in comparisons])),
            meanFlips=float(np.mean([np.sum(w[:,i]!=w[:,j])for i,j in comparisons])))
        result.append(out)
        print(name,out['different'],out['flipped'],*(round(out[k],4)for k in ('gap','win','sd','meanHPChange','meanFlips')))
    return result
def build():
    labels='standard,extend,swells,focus1,focus2,shelves,robustness,contest,treatment'
    summarize('DEVELOPMENT',labels)
    a={m:g for (l,m),g in raw('swells,robustness,treatment').items()}
    known={'Wave6samples':[a[DEF]]+[a[f'U_0_{j}_6']for j in range(1,5)]}
    known.update({v:[a[f'B_{v}_10_{i}']for i in range(5)]for v in ('shrink','fixed','paired','switch','D2','vote')})
    assert all([x['id']for x in run]==[x['id']for x in a[DEF]]for cases in known.values()for run in cases)
    table('INTERNAL',pool(known))
    table('TIDAL',[dict(mode=m,cell='2Boss',n=len(t),won=sum(z['win']for z in t),hp=sum(z['hp']for z in t),
                       seconds=sum(z['ns']for z in t)*1.e-9)for (l,m),t in raw('tidal').items()])
    stamp('STABILITY',dict(coverage='226 development hard fights, all repeated on the same 5 streams, original stream remains default',
        finding='No universal improvement. Some lower-spread methods give up HP or wins. Explore additional missing inventories and actual hand recourse.',
        caveat='concurrent times. Interrupted timings are development evidence only.'),
        extra=[H/'thirdMemory.json',H/'perf/treatment.gz',H/'holes.json',D/'ACCESS.csv',D/'DEVELOPMENT.csv',D/'INTERNAL.csv'],
        modules=['sensitivity7.py','fusion7.py','budget7.py','holes7.py','decision7.py'])
if __name__=='__main__':build()
