"""Point estimates and 5000 whole-unit percentile draws. HP, pp or HP squared."""
from base import *
import numpy as np
from itertools import combinations
from math import fsum
from collections import Counter
NBOOT=5000
SEED=20261220
def avg(a):
    a=list(a)
    return fsum(a)/len(a) if a else None
def means(rows):
    return {k:avg(v[k] for v in rows) for k in rows[0]}
def intervals(rows,groups=None,weights=None):
    if not rows:return {}
    fields=list(rows[0])
    z=np.array([[r[k] for k in fields] for r in rows],float)
    assert np.isfinite(z).all()
    groups=np.asarray(groups if groups is not None else ['all']*len(z))
    weights=Counter(groups) if weights is None else weights
    assert set(groups)==set(weights)
    point=np.zeros(z.shape[1])
    out=np.zeros((NBOOT,z.shape[1]))
    g=np.random.default_rng(SEED)
    for k in sorted(weights):
        a=z[groups==k]
        w=weights[k]/sum(weights.values())
        point+=w*a.mean(0)
        for j in range(0,NBOOT,100):
            ids=g.integers(len(a),size=(100,len(a)))
            out[j:j+100]+=w*a[ids].mean(1)
    return {k:v.tolist() for k,v in zip(fields,np.vstack([point,np.percentile(out,[2.5,97.5],axis=0)]).T)}
def feature_one(root,key):
    d={}
    for tag,v in key['cells'].items():
        pr=root['pred'][tag]
        d.update({tag+'_'+k:y for k,y in dict(net=v['net'],open=v['opening']-v['end'],win=100*int(v['win']),
            death=100*(1-int(v['win'])),spent=v['spent'],hp=v['hp'],opening=v['opening'],end=v['end'],
            pred=pr['loss'],pwin=pr['win']*100,loss_error=v['net']-pr['loss'],win_error=pr['win']*100-100*int(v['win'])).items()})
    for a,row in root['original'].items():
        d.update({'hist_'+a+'_'+k:y for k,y in dict(net=row['hp']-row['finish'],open=row['opening']-row['finish'],
            win=100*int(row['win']),spent=row['spent'],hp=row['hp'],opening=row['opening'],
            pred=root['scores'][a]['R_loss'],pwin=100*root['scores'][a]['R_win']).items()})
    for p in ['N','R','hist']:
        for k in list(d):
            if k.startswith(p+'_P_'):
                s=k[len(p)+3:]
                d[p+'_'+s]=d[k]-d[p+'_L_'+s]
    for k in ('net','open','win','spent','pred','pwin','loss_error','win_error'):
        d['R_minus_N_'+k]=d['R_'+k]-d['N_'+k]
    for k in ('pred','pwin','net','win'):d['R_minus_hist_'+k]=d['R_'+k]-d['hist_'+k]
    for tag in ('N','R'):
        for j,name in enumerate((91061,92317,93871)):
            pre=tag+'_'+str(name)
            for side in 'LP':
                q=root['pred'][tag+'_'+side]
                d[pre+'_'+side+'_pred']=q['loss3'][j]
                d[pre+'_'+side+'_pwin']=q['win3'][j]*100
            for col in ('pred','pwin'):
                d[pre+'_'+col]=d[pre+'_P_'+col]-d[pre+'_L_'+col]
            d[pre+'_loss_error']=d[tag+'_net']-d[pre+'_pred']
            d[pre+'_win_error']=d[pre+'_pwin']-d[tag+'_win']
    return d
def mcerr(arms,group,weights):
    # Paired key bootstrap with the list of sampled worlds held fixed.
    cols=['N_net','R_net','N_loss_error','R_loss_error','N_win','R_win','N_win_error','R_win_error','R_minus_N_net','R_minus_N_win']
    a=np.array([[[row[k] for k in cols] for row in root] for root in arms])
    n,k,d=a.shape
    if k==1:return None
    freq=Counter(group)
    w=np.array([weights[e]/sum(weights.values())/freq[e] for e in group])
    rng=np.random.default_rng(SEED+10)
    z=np.empty((NBOOT,d))
    for j in range(0,NBOOT,100):
        ix=rng.integers(k,size=(100,n,k))
        z[j:j+100]=(a[np.arange(n)[None,:,None],ix].mean(axis=2)*w[None,:,None]).sum(1)
    bounds=np.percentile(z,[2.5,97.5],axis=0)
    se=np.sqrt((a.var(1,ddof=1)*(w**2/k)[:,None]).sum(0))
    return {key:dict(conditional95=bounds[:,j].tolist(),bootstrap_se=z[:,j].std(ddof=1),paired_se=se[j]) for j,key in enumerate(cols)}
def boss(data):
    groups=[];rows=[];arms=[];worlds=[];partial=[];sides=[];old=[]
    weights=load(RES/'design.json')['eligible']
    for v in data:
        a=[feature_one(v,k) for k in v['rows']]
        if a:partial.append(means(a));sides.append(v['boss'])
        if not v['complete']:continue
        p=means(a)
        arms.append(a);groups.append(v['boss']);rows.append(p)
        worlds.append(dict(id=v['id'],enemy=v['boss'],**p))
        old.append(dict(id=v['id'],changed=any(r['hp']!=r['opening'] for r in v['original'].values()),
            **{t+'_'+k+'_'+f:v['scores'][t][k+'_'+f] for t in 'LP' for k in 'NR' for f in ['loss','win']}))
    # All inference units above are worlds, not physical fights.
    tab=intervals(rows,groups,weights)
    obj=dict(worlds=len(rows),assigned=len(data),population=weights,n=Counter(groups),overall=tab,mc=mcerr(arms,groups,weights),
       enemies={g:intervals([a for a,k in zip(rows,groups) if g==k]) for g in weights},
       unweighted=means(rows),partial=intervals(partial,sides,weights) if len(partial)!=len(rows) else 'same',
       historical_changed=sum(x['changed'] for x in old),historical=old)
    return obj,worlds
def metrics(v):
    cells=sorted(v['rows'],key=lambda r:(r['m'],r['k']))
    m=len(v['suffix']);k=len(cells)//m
    assert [(x['m'],x['k']) for x in cells]==[(i,j) for i in range(m) for j in range(k)] and m>=2 and k>=2
    y=np.array([[x['cells'][a]['net'] for a in 'AB'] for x in cells],float).reshape(m,k,2)
    r={}
    for a,z in zip('ABD',[y[:,:,0],y[:,:,1],y[:,:,0]-y[:,:,1]]):
        c=sum(np.dot(x-x.mean(),x-x.mean())/(k-1) for x in z)/m
        u=z.sum(1)/k;w=np.dot(u-u.mean(),u-u.mean())/(m-1)
        g=w-c/k
        r.update({a+'_'+f:t for f,t in dict(mean=z.mean(),combat=c,observed_menu=w,menu=g,vary=float(np.ptp(z)>0),
           vary_suffix=float(np.ptp(u)>0),variance_base=g/m+c/(m*k),
           variance_more_menus=g/(2*m)+c/(2*m*k),variance_more_keys=g/m+c/(2*m*k),
           gain_more_menus=g/(2*m)).items()})
    for f in ['combat','menu']:
        r[f+'_saving']=r['A_'+f]+r['B_'+f]-r['D_'+f]
    d=y[:,:,0]-y[:,:,1]
    signs=np.sign(d.mean(1))
    pairs=[x*y for x,y in combinations(signs,2)]
    halves=np.sign(d[:,:k//2].mean(1))*np.sign(d[:,k//2:].mean(1))
    r.update(reversed_observed=avg(t<0 for t in pairs),tie_either=avg(t==0 for t in pairs),
             noise_flip=np.mean(halves<0),noise_tie=np.mean(halves==0),d_tie=np.mean(d==0))
    for j,a in enumerate('AB'):
        wins=np.array([int(x['cells'][a]['win']) for x in cells])
        r[a+'_win']=wins.mean()
        r[a+'_zero']=np.mean([x['cells'][a]['end']==0 for x in cells])
        r[a+'_dead']=int(wins.sum()==0)
        r[a+'_always']=int(wins.sum()==len(wins))
        r[a+'_skip']=int(v['first'][j]==3)
    leng=[x['h'] for x in v['suffix']]
    r.update(length=avg(leng),length_var=np.var(leng,ddof=1),empty=avg(h==0 for h in leng),
             both_dead=r['A_dead']*r['B_dead'],both_win=r['A_always']*r['B_always'],win_diff=r['A_win']-r['B_win'],
             late=float(v['t']>=2/3),different_L=float(v['first'][0]!=v['first'][2]),zero_edit=avg(i==0 for i in v['edit']),
             edit=avg(v['edit']),duplicate_supply=1-len(set(v['supply']))/m)
    return {k:float(x) for k,x in r.items()}
def growth(data):
    grouping=defaultdict(list);complete=[x for x in data if x['complete']]
    freq=Counter(a['seed'] for x in data for a in x['suffix'])
    values={v['root']:metrics(v) for v in complete}
    records=[]
    for v in complete:
        s=v['stage'];t=v['horizon'];uid=v['root']
        records.append(dict(root=uid,stage=s,horizon=t,**values[uid]))
        exclusive=all(freq[z['seed']]==1 for z in v['suffix'])
        tags=['overall',s,t,s+'/'+t]
        if s=='A2ML':tags+=['A2ML/'+t+('/late' if v['t']>=2/3 else '/middle')]
        if t=='fixed':tags+=['fixed/'+str(v['h']),s+'/h'+str(v['h'])]
        if exclusive:tags+=['disjoint','disjoint/'+s+'/'+t]
        for tag in tags:grouping[tag].append(v)
    def table(group):
        stats=[values[x['root']] for x in group]
        labels=[v['stage']+'/'+v['horizon'] for v in group]
        lenses=[d['h'] for x in group for d in x['suffix']]
        count=sum(lenses)
        lengths=Counter(lenses)
        a=dict(n=len(group),lengths=lengths,menus=count,diverged=sum(x['split'] for x in group),
            shortened=sum(x['h']!=x['requested'] for x in group),drift=sum(x['drift'] for x in group),
            skip_next={k:sum(x['skips'][k] for x in group) for k in 'AB'},
            estimates=intervals(stats,labels))
        return a
    pairs=[c['cells']['A']['net']-c['cells']['B']['net'] for v in data for c in v['rows']]
    return dict(tables={k:table(g) for k,g in grouping.items()},assigned=len(data),complete=len(complete),
        partial_pair_D=avg(pairs),donors=len(freq),frequency=Counter(freq.values()),half_keys=1),records
def main():
    z=load(RES/'observations.gz')
    b,bw=boss(z['B'])
    g,gr=growth(z['G'])
    for name,report,table in [('boss',b,bw),('growth',g,gr)]:
        p=RES/(name+'-summary.json.gz')
        if p.exists():assert sig(load(p))==sig(report)
        else:
            save(p,report)
            writecsv(RES/(name+'-units.csv'),table)
    print(b['overall']['N_loss_error'],g['tables']['overall']['estimates']['D_menu'])
if __name__=='__main__':main()
