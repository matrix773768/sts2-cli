"""Independent readers of the committed CSV and the frozen table. No producer imports."""
from base import *
from math import fsum
from itertools import combinations
import numpy as np
def close(x,y):
    np.testing.assert_allclose(x,y,atol=1e-8,rtol=1e-10)
def estimate(x):
    return fsum(x)/len(x)
def test_reference():
    def invoke(*args):
        return subprocess.check_output([sys.executable,'-B','-X','utf8',H/'check.py',*args],cwd=H,text=True).strip()
    assert invoke('--test')=='OK'
    text=invoke('--index',OUT/'boss-index.json.gz')
    assert '1019' in text
    b=orjson.loads(invoke('--boss',RES/'boss-loss.csv'))
    g=[orjson.loads(s) for s in invoke('--growth',RES/'growth-loss.csv').splitlines()]
    bs=load(RES/'boss-summary.json.gz')
    gs=load(RES/'growth-summary.json.gz')
    keys=['N_net','R_net','N_pred','R_pred','N_loss_error','R_loss_error','R_minus_N_net']
    assert b['n']==bs['worlds'] and b['k']==2
    for k,field in zip(['N','R','predicted_N','predicted_R','N_actual_minus_pred','R_actual_minus_pred','R_minus_N'],keys):
        close(b[k][0],bs['unweighted'][field])
    for row in g:
        tab=gs['tables'][row['stage']+'/'+row['horizon']]
        assert row['n']==tab['n']
        for k,x in row.items():
            if k not in ('n','stage','horizon'):close(tab['estimates'][k][0],x)
    return dict(census=text,boss_unweighted=b,growth=g)
def stratified(blocks,pop):
    # Generates all 5000 multiplicity vectors directly. Order fixed by world IDs.
    order=sorted(pop)
    gen=np.random.Generator(np.random.PCG64(20261220))
    z=[]
    for e in order:
        a=np.array(blocks[e],float)
        n=len(a)
        ix=gen.integers(0,n,(5000,n))
        count=np.bincount((ix+np.arange(5000)[:,None]*n).ravel(),minlength=5000*n).reshape(5000,n)
        z.append(np.vstack((np.full((1,n),1/n),count/n))@a*(pop[e]/sum(pop.values())))
    draws=np.sum(z,axis=0)
    return np.vstack([draws[0],np.quantile(draws[1:],[.025,.975],axis=0)]).T
def independent_b(data):
    pop=Counter();byid={}
    for r in readcsv(RES/'population.csv'):
        if r['allocation'] in ('include','unselected'):pop[r['enemy']]+=1
        if r['allocation']=='include':byid[int(r['world'])]=r['enemy']
    assert sum(pop.values())==945 and len(byid)==512
    score={r['id']:r for r in load(RES/'forecasts.gz')}
    assert len(score)==512
    b=load(RES/'boss-summary.json.gz')
    cols='N_net R_net N_pred R_pred N_loss_error R_loss_error N_win R_win N_pwin R_pwin N_win_error R_win_error R_minus_N_net R_minus_N_win'.split()
    groups=defaultdict(list);k=0
    for q in data:
        if not q['complete']:continue
        s=score[q['id']]
        assert s['world']==q['world'] and s['boss']==byid[q['world']]
        assert len(q['rows'])==2
        def delta(p,metric):
            def mean(arm):
                tag=p+'_'+arm
                if metric in ('win3','loss3'):return estimate(s['pred'][tag][metric])
                return estimate([float(v['cells'][tag]['win']) if metric=='win' else v['cells'][tag]['hp']-v['cells'][tag]['end'] for v in q['rows']])
            return mean('P')-mean('L')
        n,r,p,t=[delta(a,k) for k in ('net','loss3') for a in 'NR']
        nw,rw,u,v=[100*delta(a,k) for k in ('win','win3') for a in 'NR']
        groups[s['boss']].append([n,r,p,t,n-p,r-t,nw,rw,u,v,u-nw,v-rw,r-n,rw-nw])
        k+=1
    assert k==b['worlds'] and b['population']==pop
    for key,y in zip(cols,stratified(groups,pop)):close(b['overall'][key],y)
    for e in groups:
        for key,y in zip(cols,stratified({e:groups[e]},{e:1})):close(b['enemies'][e][key],y)
    return dict(n=k,columns=cols,enemy=list(sorted(pop)))
def paired_variance(x):
    # Sample variance via all unordered pairs, independent of centering implementation.
    return fsum((a-b)**2 for a,b in combinations(x,2))/(len(x)*(len(x)-1))
def independent_g(data):
    g=load(RES/'growth-summary.json.gz')
    groups=defaultdict(list)
    cols=[k+'_'+f for k in 'ABD' for f in ['mean','combat','observed_menu','menu']]
    cols+=['combat_saving','menu_saving','reversed_observed','tie_either','noise_flip','noise_tie','both_dead']
    allroots={v['root']:v for v in readcsv(RES/'growth-units.csv')}
    for q in data:
        if not q['complete']:continue
        vals={(z['m'],z['k']):[z['cells'][a]['hp']-z['cells'][a]['end'] for a in 'AB'] for z in q['rows']}
        assert sorted(vals)==[(m,k) for m in range(4) for k in range(2)]
        row=[]
        for f in (lambda a,b:a,lambda a,b:b,lambda a,b:a-b):
            x=[[f(*vals[m,k]) for k in (0,1)] for m in range(4)]
            c=estimate([paired_variance(v) for v in x])
            means=list(map(estimate,x))
            w=paired_variance(means)
            row.extend([estimate(means),c,w,w-c/2])
        row.extend([row[i]+row[i+4]-row[i+8] for i in (1,3)])
        for pairs in [list(combinations(means,2)),x]:
            row.extend([sum(a*b<0 for a,b in pairs)/len(pairs),sum(a*b==0 for a,b in pairs)/len(pairs)])
        row.append(float(all(a['end']==0 for v in q['rows'] for a in v['cells'].values())))
        for i,name in enumerate(cols):close(row[i],float(allroots[q['root']][name]))
        groups[q['stage']+'/'+q['horizon']].append(row)
    assert len(groups)==8
    for part,rows in groups.items():
        for field,y in zip(cols,stratified({part:rows},{part:1})):close(g['tables'][part]['estimates'][field],y)
    population={k:len(v) for k,v in groups.items()}
    for field,y in zip(cols,stratified(groups,population)):close(g['tables']['overall']['estimates'][field],y)
    return dict(n=population,columns=cols)
def review():
    z=load(RES/'observations.gz')
    r=dict(reference=test_reference(),boss=independent_b(z['B']),growth=independent_g(z['G']),inputs={n:digest(RES/n) for n in
       ['observations.gz','forecasts.gz','boss-summary.json.gz','growth-summary.json.gz','boss-loss.csv','growth-loss.csv','growth-units.csv','boss-units.csv']})
    p=RES/'independent.json'
    if p.exists():assert load(p)==r
    else:put(p,r)
    print('Independent estimates and 5000-draw bounds agree.',r['boss']['n'],sum(r['growth']['n'].values()))
if __name__=='__main__':review()
