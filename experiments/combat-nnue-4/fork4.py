"""Post-lock explanation. Decompose the observed paired trajectory at its
first policy divergence. This accounting identity is not a causal estimator."""
from series4 import *
import itertools
def inspect():
    cfg=valid()
    metrics=[]
    totals=[]
    cases=[]
    for group in ('L','R','H'):
        for room in ('Normal','Weak'):
            roster=[r for r in sel(group,cfg) if r['room']==room]
            batch=[load(group,r) for r in roster]
            for before in ['G1','B8a','Randa','Samea','Rawa','G3a']+(['T','TG'] if group=='H' else []):
                ledger=[]
                for donor,rolls in zip(roster,batch):
                    for i,pair in enumerate(rolls):
                        a=pair[before];b=pair['Focusa']
                        assert a['salt']==b['salt']
                        net=a['paid']-b['paid']
                        z=dict(group=group,room=room,base=before,rank=donor['rank'],enemy=donor['enemy'],condition=i,paid_a=a['paid'],paid_b=b['paid'],net=net)
                        at=0
                        diff=None
                        for j,(x,y) in enumerate(itertools.zip_longest(a['steps'],b['steps'])):
                            assert x and y and x[:2]==y[:2]
                            if x[2]==y[2]:
                                assert x[:13]==y[:13]
                                at+=x[5]
                                continue
                            assert x[13] and y[13]
                            diff=j
                            z.update(phase=j,size=x[1],state=x[0],bill_before=at,choice_a=x[2],choice_b=y[2],
                                     actions_a=' '.join(map(str,unpackpath(x))),actions_b=' '.join(map(str,unpackpath(y))),
                                     first_a=x[5],first_b=y[5],later_a=a['paid']-at-x[5],later_b=b['paid']-at-y[5])
                            immediate=x[5]-y[5]
                            z.update(now=immediate,future=net-immediate)
                            break
                        if diff is None:
                            assert net==0 and a['last']==b['last']
                            z.update(phase=-1,now=0,future=0)
                        ledger.append(z)
                metrics.extend(ledger)
                active=[r for r in ledger if r['phase']>=0]
                totals.append(dict(group=group,room=room,base=before,n=len(ledger),differ=len(active),
                      first=sum(r['phase']==0 for r in active),better=sum(r['net']>0 for r in ledger),worse=sum(r['net']<0 for r in ledger),
                      over5=sum(r['net']< -5 for r in ledger),save5=sum(r['net']>5 for r in ledger),
                      **{k:mean(r[k] for r in ledger) for k in ['now','future','net']}))
                if active:cases.extend([min(active,key=lambda r:r['net']),max(active,key=lambda r:r['net'])])
    save('review/first.gz',metrics)
    table('SPLITS.csv',totals);table('EXTREMES.csv',cases)
def unpackpath(v):return list(v[3].to_bytes(v[4],'little'))
if __name__=='__main__':inspect()
