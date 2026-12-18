"""Second arithmetic implementation from native settlements. Never imports primary statistics."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from session import *
def rows(k):
    with (P/k).open('r',encoding='utf8',newline='') as stream:return list(csv.DictReader(stream))
def check(row,**truth):
    for k,z in truth.items():
        assert abs(float(row[k])-z)<1e-9,(row,k,z)
def main():
    guard(late=True);identity();verify_code(read(LOCK)['code'])
    full=obj(R/'proof.json.gz');primary=obj(R/'ledger.json.gz')
    assert full['source']==primary['played']==pin(R/'played.json')
    key=lambda v:(v['seed'],v['room'],v['name'])
    raw=sorted(full['rows'],key=key)
    for a,b in zip(raw,sorted(primary['rows'],key=key),strict=True):
        assert all(a[k]==b[k] for k in a if k!='inner_predictions')
    names=sorted({a['name'] for a in raw});ids=sorted({a['seed'] for a in raw})
    seats=sorted({key(a)[:2] for a in raw})
    assert names==sorted(['P0',*NAMES]) and len(seats)*13==len(raw)
    assert len(set(map(key,raw)))==len(raw)
    mask={g:np.asarray([a[1]==g for a in seats]) for g in TIERS}
    def array(k):
        return np.array([v[k] for v in raw],float).reshape(-1,len(names))
    vals={k:array(k) for k in ('Y','win','potions','fairy','lizard','cpu','wall','forward','det','inner','submitted','quotes','applied','tape')}
    pos={s:j for j,s in enumerate(ids)};size=len(ids)
    family=np.zeros((size,2,27))
    for j,(s,r) in enumerate(seats):
        family[pos[s],TIERS.index(r)]=np.r_[1,vals['Y'][j],vals['win'][j]]
    draws=20000;rng=np.random.Generator(np.random.PCG64(26121890));hist=[]
    for i in range(0,draws,125):
        # Whole ancestors with all their rooms. Directly sum their contributions.
        sample=rng.choice(size,(125,size),replace=True)
        tot=family[sample].sum(1)
        hist.append(tot[:,:,1:]/tot[:,:,:1])
    h=np.concatenate(hist)
    bs={g:h[:,j] for j,g in enumerate(TIERS)}
    bs['balanced']=h.mean(1)
    def equal(g,x):
        if g=='balanced':return .5*sum(x[z].mean() for z in mask.values())
        return x[mask[g]].mean()
    def members(tag):return [j for j,n in enumerate(names) if n==tag or n[9:]==tag]
    for r in rows('versions.csv')+rows('rates.csv'):
        idx=members(r['name']);g=r['room']
        m=mask.get(g,np.ones(len(seats),bool))
        for k,v in vals.items():
            if k not in r:continue
            x=v[:,idx]
            t=x[m].sum() if k in ('det','inner','submitted','quotes','applied','tape') else equal(g,x)
            check(r,**{k:t})
    for r in rows('contrasts.csv'):
        label=r['training'];room=r['room'];test=r['contrast']
        active=[s for s in SEEDS if label in ('all',str(s)) or label.startswith('omit-') and not label.endswith(str(s))]
        assert active
        A=[];B=[]
        def idx(s,w,m):return names.index(f'{s}-W{w}-{m}')
        for s in active:
            if test.endswith('-P0'):
                A.append(names.index(f'{s}-'+test[:-3]));B.append(names.index('P0'))
            elif test.startswith('TD-MC'):
                for w in (40,160):
                    if '@' in test and not test.endswith(str(w)):continue
                    A.append(idx(s,w,'TD'));B.append(idx(s,w,'MC'))
            elif test.startswith('W160-W40'):
                for m in ('TD','MC'):
                    if '@' in test and not test.endswith(m):continue
                    A.append(idx(s,160,m));B.append(idx(s,40,m))
            else:
                assert test=='interaction'
                A.extend([idx(s,160,'TD'),idx(s,40,'MC')]);B.extend([idx(s,160,'MC'),idx(s,40,'TD')])
        factor=2 if test=='interaction' else 1
        def delta(a):return (a[:,A]-a[:,B])*factor
        dy=delta(vals['Y']);dw=delta(vals['win']);hist=bs[room]
        low,high=np.quantile(delta(hist[:,:13]).mean(1),[.025,.975])
        wl,wh=np.quantile(delta(hist[:,13:]).mean(1)*100,[.025,.975])
        check(r,Y=equal(room,dy),win_pp=100*equal(room,dw),lo=low,hi=high,win_lo=wl,win_hi=wh)
        if factor==1:
            sub=mask.get(room,np.ones(len(seats),bool))
            check(r,pairs=dy[sub].size,rescues=(dw[sub]==1).sum(),failures=(dw[sub]==-1).sum(),
                    lower10=(dy[sub]<=-10).sum(),worst=dy[sub].min(),q05=np.percentile(dy[sub],5),
                    **{k:equal(room,delta(vals[k])) for k in ['potions','fairy','lizard']})
    dev=rows('dev.csv');curves=rows('curves.csv')
    for n in names:
        if n=='P0':continue
        for stage in ('selected','last'):
            data=[v for v in dev if v['name']==n and v['stage']==stage and v['type']=='tier']
            rmse=np.sqrt(sum(float(v['rmse'])**2 for v in data)/2)
            candidates=[float(v['balanced']) for v in curves if v['name']==n]
            assert abs(rmse-(min(candidates) if stage=='selected' else candidates[-1]))<1e-9
    slate=rows('menu-rows.csv');assert len(slate)==64
    for row in rows('menu.csv'):
        n=row['name'];y=np.array([[float(v['Y0']),float(v['Y1'])] for v in slate])
        pred=np.array([[float(v[n+'_0']),float(v[n+'_1'])] for v in slate])
        gap=np.diff(y,axis=1).ravel();d=np.diff(pred,axis=1).ravel()
        switch=(d>0)&(n!='P0')
        check(row,absolute_rmse=np.linalg.norm(y-pred)/np.sqrt(y.size),gap_rmse=np.linalg.norm(d-gap)/8,
              hp=gap[switch].sum()/64,switch=switch.sum(),non_tie=(gap!=0).sum())
    assert sum(z['models'] for z in read(P/'replay.json'))==104
    for a in read(P/'replay.json'):open_pin(a['original']);open_pin(a['replayed'])
    v=dict(ledger=pin(R/'ledger.json.gz'),second=pin(R/'proof.json.gz'),assignments=full['status'],
        counts={k:int(v.sum()) for k,v in mask.items()},ancestors=len(ids),pairs=len(seats),battles=len(raw),
        zero_C=sum(a['C']==0 for a in raw if a['name']=='P0'),base_deaths=sum(not a['win'] for a in raw if a['name']=='P0'),
        contrasts=len(rows('contrasts.csv')),bootstrap=draws,inner=int(vals['inner'].sum()),proved=int(vals['submitted'].sum()),
        first_C_quotes=sum(v['inner_predictions'] for v in raw),outer=int(vals['det'].sum()),repeat=104,unresolved=0,
        archive_inputs=[pin(R/k) for k in ('start.json','locked.json','trained.json','cold.json','frozen.json.gz','played.json')])
    emit('verified.json',v);print(v['battles'],v['inner'],v['contrasts'],flush=True)
if __name__=='__main__':main()
