"""Audit outlying demand, paired survival, timing and alternate resampling."""
from lab3 import *
from collections import Counter,defaultdict
import random,math,numpy as np
def main():
    cfg=get(D/'MIGRATION-LOCK.json')['plan']
    outcomes=[];timing=[];warning=[];differences=defaultdict(list)
    for j,r in enumerate(cfg['rows']):
        z={m:[get(W/f'trial/{rep}-{j}-{m}.gz')for rep in [0,1]]for m in 'FTPUA'}
        a={m:v[0]['result']for m,v in z.items()}
        observations=[(m,int(y['settled']))for m,y in a.items()]
        for m in 'FUA':
            q=a[m]
            for i,e in enumerate(q['log']):
                hp=max([n['hp']for n in e['state'][0]['enemies']]+[0])
                if hp>1e6 or max(x[2]for x in e['rank'])>=1e6:
                    warning.append(dict(j=j,m=m,i=i,turn=e['turn'],hp=hp,life=e['hp'],min_q=e['value'],max_q=max(x[2]for x in e['rank'])))
        ratio=[p['whole']/q['whole']for p,q in zip(z['F'],z['P'])]
        both=sum(t['whole']for t in z['F'])/sum(t['whole']for t in z['P'])
        if max(ratio)>20:
            timing.append(dict(j=j,id=r['id'],enc=z['F'][0]['enc'][0],first=ratio[0],back=ratio[1],average=both,
                edges=sum(q['work'][0]for q in a['F']['log']),maximum=max(q['work'][0]for q in a['F']['log'])))
        f=a['F'];u=a['U'];delta=f['settled']-u['settled']
        differences[r['cell']].append((r['donor'],delta))
        if f['won']!=u['won']:outcomes.append(dict(j=j,id=r['id'],cell=r['cell'],donor=r['donor'],**dict(observations)))
    # Reproduce the evidence for F vs U from the 72 individual settlements.
    rng=random.Random(881101);donors=sorted({k for v in differences.values()for k,g in v});dist=[]
    while len(dist)<20000:
        c=Counter(rng.choices(donors,k=len(donors)))
        try:v=sum(sum(g*c[k]for k,g in ids)/sum(c[k]for k,g in ids)for ids in differences.values())/4
        except ZeroDivisionError:continue
        dist.append(v)
    print('F-U',np.quantile(dist,[.025,.975]),'tail',len(warning),'overrun',len(timing))
    table('REVERSED',outcomes);table('STAGE',warning);table('SLOW',timing)
    record(W/'review/secondary.json',dict(quantile=np.quantile(dist,[.025,.975]).tolist(),draws=20000))
if __name__=='__main__':main()
