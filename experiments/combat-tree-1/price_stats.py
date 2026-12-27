"""Separate first-fragment evaluation from the within-tree committed response."""
from score import *
def readtab(name):
    with (DOC/(name+'.csv')).open(encoding='utf8') as f:return list(csv.DictReader(f))
def stats():
    raw=readtab('REPRICE');flow=readtab('MASS');c=readtab('CONSISTENCY')
    menu=readtab('ACTIONS')
    av=[];pairs=[];detail=[];consistency=[]
    for subset,room in [('eval','Normal'),('eval','Weak'),('legacy','Normal'),('legacy','Weak')]:
        def match(x):return x['panel']==subset and x['room']==room
        base=[r for r in raw if match(r)]
        meta=dict(panel=subset,room=room)
        for a in list(dict.fromkeys(r['a'] for r in base)):
            m=[x for x in base if x['a']==a];valid=[x for x in m if x.get('optimism')]
            v=[x for x in flow if match(x) and x['a']==a]
            q=dict(**meta,arm=a,n=len(m),ok=len(valid),failed=sum(bool(int(x['invalid'])) for x in m))
            if valid:
                for k in ('first','frozen','optimism','quote'):q[k]=mean(float(x[k]) for x in valid)
                q['abs']=mean(abs(float(x['optimism'])) for x in valid)
                q['miss_rate']=sum(int(x['miss']) for x in valid)/sum(int(x['tickets']) for x in valid)
                q['hit_per_ticket']=sum(int(x['hit']) for x in valid)/sum(int(x['tickets']) for x in valid)
            if v:q.update({k:mean(float(x[k]) for x in v) for k in list(v[0])[5:]})
            av.append(q)
        for before,after in compare():
            idx={z['rank']:z for z in base if z['a']==before};y={z['rank']:z for z in base if z['a']==after}
            good=[]
            for key,a in idx.items():
                b=y[key]
                if not all(z.get('optimism') for z in (a,b)):continue
                x=dict(**meta,rank=key,base=before,test=after,change=int(a['ix']!=b['ix']),
                    **{k:float(a[k])-float(b[k]) for k in ('first','frozen','quote')})
                detail.append(x);good.append(x)
            if good:
                pairs.append(dict(**meta,base=before,test=after,n=len(good),changed=sum(r['change'] for r in good),
                     **{k:mean(r[k] for r in good) for k in ('first','frozen','quote')},over1=sum(r['first']< -1 for r in good),over5=sum(r['first']< -5 for r in good)))
        cells=defaultdict(list)
        for row in c:
            if match(row):cells[row['rank']].append(row)
        for name in ['mu','partial','all']:
            drifts=[mean(float(z[name])-float(z['direct']) for z in group) for group in cells.values()]
            spread=[mean(abs(float(z[name])-float(z['direct'])) for z in group) for group in cells.values()]
            best=[min(float(z['mu']) for z in g)-min(float(z[name]) for z in g) for g in cells.values()]
            consistency.append(dict(**meta,rule=name,n=len(cells),signed=mean(drifts),mae=mean(spread),best_drop=mean(best)))
    table('REPRICE_MEANS.csv',av);table('REPRICE_PAIRS.csv',pairs);table('FRAGMENTS.csv',detail);table('DRIFT.csv',consistency)
if __name__=='__main__':stats()
