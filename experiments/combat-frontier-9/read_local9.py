"""Only paired receipts. No solver or policy imports."""
from f9 import *
import numpy as np
def summarize(items,tag):
    if not items:return None
    donors=sorted({x['donor']for x in items})
    samples=np.array([[sum(x['avg'] for x in items if x['donor']==k),sum(x['donor']==k for x in items)]for k in donors])
    take=samples[np.random.default_rng(835122).integers(len(donors),size=(10000,len(donors)))].sum(axis=1)
    low,high=np.quantile(take[:,0]/take[:,1],[.025,.975])
    return dict(sample=tag,n=len(items),donors=len(donors),arm=items[0]['arm'],ref=items[0]['ref'],
        avg=st.fmean(x['avg']for x in items),low=low,high=high,
        moved=sum(x['move']for x in items),better=sum(x['avg']>0 for x in items),worse=sum(x['avg']<0 for x in items),
        rescue=sum(x['rescue']for x in items),lost=sum(x['lost']for x in items),
        worst=min(x['avg']for x in items),best=max(x['avg']for x in items),severe=sum(x['avg']<=-5 for x in items))
def main():
    verify('PAIRS')
    entries=[];score=[];copies=[];stats=[];roots=[]
    for case in get(W/'picks.json'):
        o=case['o'];i=o['n'];p=get(W/f'paired/{i}.gz')
        assert p['plan']==case and p['source']==digest(U/f'paired/T/{i}.gz')
        vals=defaultdict(dict);best=case['best'];ok=case['ok']
        common=all(ok[k]for k in ('D0E0','D0E1','D1E0','D1E1'))
        for z in p['trials']:
            u=z['u'];a=z['a']
            assert u not in vals[a] and z['key']==75181*10**10+i*10**6+u*7919
            assert z['tape'][:len(o['words'][a])]==o['words'][a]
            vals[a][u]=z['hp']
            copies.append(dict(n=i,ix=a,u=u,hp=z['hp'],fresh=int(z['fresh']),s=z['s'],replay=z['replay']))
        assert sorted(vals)==case['test'] and all(sorted(v)==list(range(16))for v in vals.values())
        roots.append(dict(n=i,id=o['id'],donor=o['donor'],cell=o['cell'],round=o['turn'],joint=int(common),**{k:int(v) for k,v in ok.items()}))
        for name,a in best.items():
            score.append(dict(n=i,id=o['id'],arm=name,ix=a,avg=st.mean(vals[a].values()),wins=sum(x>0 for x in vals[a].values())))
        for name,base in [('D0E0','fast'),('D1E1','fast'),('D0E0','plan'),('D1E0','plan'),('D0E1','plan'),('D1E1','plan'),
                ('D1E0','D0E0'),('D0E1','D0E0'),('D1E1','D0E1'),('D1E1','D1E0'),('D1E1','D0E0'),
                ('D1E1','U4E1'),('attack','D0E0'),('shield','D0E0')]:
            left=vals[best[name]];right=vals[best[base]]
            diff=[left[u]-right[u]for u in range(16)]
            entries.append(dict(n=i,id=o['id'],cell=o['cell'],donor=o['donor'],arm=name,ref=base,ix=best[name],old=best[base],move=int(best[name]!=best[base]),
              avg=st.mean(diff),se=st.stdev(diff)/4,rescue=sum(left[u]>0==right[u]for u in left),lost=sum(right[u]>0==left[u]for u in left),
              common=int(common),both=int(ok.get(name,True) and ok.get(base,True))))
    for a,b in sorted({(x['arm'],x['ref']) for x in entries}):
        for group in ('all','common','both'):
            s=summarize([x for x in entries if x['arm']==a and x['ref']==b and (group=='all'or x[group])],group)
            stats.append(s)
            if group=='all':print(a,b,s['moved'],round(s['avg'],3),round(s['low'],3),round(s['high'],3),s['rescue'],s['lost'])
    table('LOCAL',stats);table('DELTA',entries);table('ROOT',roots);table('ACTUAL',score);table('TICKETS',copies)
    print('n',len(copies),sum(x['fresh']for x in copies),sum(x['joint']for x in roots))
    print([(e['n'],e['avg'])for e in entries if e['arm']=='D1E1'and e['ref']=='D0E0'and e['move']])
if __name__=='__main__':main()
