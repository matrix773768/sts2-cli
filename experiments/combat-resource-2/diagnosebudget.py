
"""Symmetric new-condition development check. Do not train on receipt data."""
from measurebudget import *
from itertools import combinations
def review(label):
    d=get(label+'.gz');ct=Counter();families=defaultdict(list);split=[];raw=[]
    for g in d['cases']:
        n=g['head']['resource'];base=n['pool'][n['source']]
        ct['anchors']+=int(n['anchor']==n['source'])
        ct['shares_lead']+=int(base['path'][0]==n['aa'][0])
        ct['same_match12']+=g['index'].get('match2')==g['index'].get('match1')!=None
        ct['menu']+=len(n['pool'])
        ct['dose2']+=n['gain'][2]>n['gain'][1]
        for col in n['probe']:
            if not col:ct['unresolved']+=1;continue
            ct['reveal']+=1
            for i,x in enumerate(col['probe']):
                ct['edges'+str(i)]+=x['edges']
                ct['uses'+str(i)]+=int(not x['fits'] and len(x['word'])>=2)
        outcomes=collect(g,label,d['count'])
        for m in NAMES:
            row=describe(g,m,outcomes)
            if m in g['index']:
                vals=outcomes[g['index'][m]]
                raw.append(dict(root=g['id'],method=m,idx=row['j'],t=vals['t'],p=vals['p']))
                for side in ['p','t']:
                    chosen=[]
                    for a in combinations(range(4),2):
                        training=[vals[side][i]for i in a]
                        test=[v for j,v in enumerate(vals['t'])if j not in a]
                        if None in training:continue
                        chosen.append(mean(test)if mean(training)>.6+.2*stdev(training)/math.sqrt(2)else 0)
                    row['split_'+side]=mean(chosen)if chosen else 0
            else:row.update(split_t=0,split_p=0)
            families[m].append(row)
    info(label,ct)
    summary={}
    for m,x in families.items():
        b=[r for r in x if r['j']is not None]
        if not b:continue
        u={k:ci(units(x,k))for k in ['real','split_t','split_p']}
        u.update({k:ci(units(b,k))for k in ['discovery','confirm','p','t']})
        u.update(count=len(b),new=sum(1-r['covered']for r in b),ok=sum(r['ok']for r in b),
            pos=sum(r['t']>0 for r in b),neg=sum(r['t']<0 for r in b),nondelete=sum(not r['deletion']for r in b))
        summary[m]=u
        info(m,len(b),u['ok'],[round(u[k]['avg'],3)for k in ['t','real','split_t','split_p']])
    return dict(funnel=ct,arms=summary),raw
def inspect_all():
    z={};rows=[]
    for label in ['mechanism','revision']:
        z[label],a=review(label);rows.extend(dict(label=label,**x)for x in a)
    dump('DEVCOLS.csv',rows);info(save('development.json',z))
if __name__=='__main__':inspect_all()
