"""Append the registered 64 columns without changing the earlier 32. No policy calls."""
from matched import *
from extra_pairs import extra_ticket
import bridge_read as br2
METHODS=['own','plain','pool','big']
def paired_sample(ref,j,n,with_missing=False):
    if ref['label']!='same':
        return sample(ref,j,n,with_missing)
    assert 32<n<=96
    first=sample(ref,j,32)
    second=bind(sample,common=extra_ticket)(data('recheck/later.gz'),j,n-32)
    return np.vstack([first,second])
def stream(j,g,n):
    ledger=EXP/f'cross-{j:02}.csv.gz'
    old=list(rows(DOC/'MATCH-MANIFEST.csv'))[j]
    assert old['sha']==digest(ledger)
    with gzip.open(ledger,'rt',encoding='utf8',newline='')as f:
        batch=list(csv.DictReader(f))
    assert len(batch)==len(g['ix'])*192
    tickets=confirm_plan()['draws']
    for k in range(n):
        label,idx=('same',k)if k<32 else('later',k-32)
        path=f"{label}/{g['name']}-{idx}.gz"
        t=data('recheck/'+path)
        v=data('verified/'+path)
        assert v['source']=='frozen'and v['sha']==digest(OUT/('recheck/'+path))
        assert t['j']==j and t['col']==idx and t['ticket']==tickets[k]==v['ticket']
        assert sorted(t['order'])==list(range(len(g['ix'])))
        assert v['settled']==[z['settled']for z in t['runs']]
        for i,b in enumerate(t['runs']):
            r=batch[i*192+k]
            assert [int(r[z])for z in ['j','position','index','column','ticket']]==[j,i,g['ix'][i],k,tickets[k]]
            d=dict(T=b['settled'],T_delta=b['settled']-v['settled'][0],T_won=int(b['won']),
                   T_ns=b['whole'],T_paid=b['paid'],T_drink=b['drink'],T_actions=len(b['tape']))
            assert all(r[key]==(str(value)if k<32 else '')for key,value in d.items())
            assert b['whole']>0
            r.update(d)
    return batch
def matrices(batch,k,n):
    return np.asarray([int(r[k])for r in batch if int(r['column'])<n],dtype=float).reshape((-1,n)).T
def calculate(n):
    safe()
    assert 32<n<=96
    cases=data('recheck/same.gz')['cases']
    assert cases==data('recheck/later.gz')['cases']
    spans=[('head',0,32),('later',32,n),('both',0,n)]
    met=list(rows(DOC/'MATCH-TIME.csv'))
    groups=collections.defaultdict(list)
    archive=[];timing=[];pairs=collections.defaultdict(list);coefs=[]
    for j,g in enumerate(cases):
        guard()
        batch=stream(j,g,n)
        archive.append(export(f'aligned{n}-{j:02}',batch))
        for phase,start,end in spans:
            get=lambda key:matrices(batch,key,n)[start:end]
            v=get('T');tms=get('T_ns')/1e6
            assert np.array_equal(hp(v),get('T_delta'))
            for m in METHODS:
                q=get(m);pms=get(m+'_ns')/1e6
                assert np.array_equal(hp(q),get(m+'_delta'))
                groups[phase,m].append((v,q))
                for i,ix in enumerate(g['ix']):
                    a=hp(v)[:,i];b=hp(q)[:,i]
                    pairs[phase,m].append(dict(j=j,position=i,index=ix,mean_T=v[:,i].mean(),mean_POR=q[:,i].mean(),
                       gap_T=a.mean(),gap_POR=b.mean(),mean_difference=(a-b).mean(),T_ms=tms[:,i].mean(),POR_ms=pms[:,i].mean(),
                       **corr(a,b)))
            for m in ['T']+METHODS:
                u=get(m+'_ns')/1e6
                steps=get('T_actions'if m=='T'else m+'_steps')
                timing.append(dict(j=j,phase=phase,m=m,n=u.size,total_ms=u.sum(),steps=int(steps.sum()),
                                   per_ms=u.mean(),median_ms=np.median(u),p95_ms=np.quantile(u,.95)))
    for (phase,m),arr in groups.items():
        for label in ['all','1Boss','2Boss','1Elite','2Elite','2Normal']:
            t=[p for p,g in zip(arr,cases,strict=True)if label=='all'or g['r']['cell']==label]
            for which in ['level','gap']:
                f=(lambda u:u)if which=='level'else(lambda u:hp(u)[:,1:])
                a,b=[np.column_stack([f(v)for v in q])for q in zip(*t)]
                x=corr(a,b)
                delta=(a-b).mean(0)
                between=corr(a.mean(0),b.mean(0),False)
                z=dict(phase=phase,m=m,label=label,scope=which,n=a.shape[1],columns=len(a),**x,
                   rho_across=between['rho'],mae=abs(delta).mean(),rms=np.mean(delta**2)**.5,
                   bias2=clean_square(a-b).mean(),meanT=a.mean(),meanPOR=b.mean(),sign=int((a.mean(0)*b.mean(0)<0).sum()))
                if phase=='head':
                    orig=next(p for p in rows(DOC/'MATCH-CORR.csv')if p['m']==m and p['label']==label and p['scope']==which)
                    assert all(str(z[k])==s or abs(float(z[k])-float(s))<1e-9 for k,s in orig.items())
                coefs.append(z)
    costs=[]
    for phase,lo,hi in spans:
        for m in ['T']+METHODS:
            y=[p for p in timing if p['m']==m and p['phase']==phase]
            z=[p for p in met if p['m']==m]
            total=sum(v['total_ms']for v in y)
            size=sum(v['n']for v in y)
            assert size==401*(hi-lo)
            costs.append(dict(phase=phase,m=m,n=size,seconds=total/1000,ms=total/size,steps=sum(v['steps']for v in y),
                   **{k+'_s':sum(int(v[k])for v in z)/1e9 if z else ''for k in ('setup','draw','wall','cpu')}))
    for key,table in [('CORR',coefs),('COST',costs),('TIME',timing),('MANIFEST',archive)]:
        save(DOC/f'MATCH{n}-{key}.csv',table)
    for (phase,m),table in pairs.items():
        save(DOC/f'MATCH{n}-{phase.upper()}-{m.upper()}.csv',table)
    print([(v['phase'],v['m'],round(v['rho'],3),round(v['var_difference'],2))for v in coefs if v['label']=='all'and v['scope']=='gap'])
if __name__=='__main__':
    n=int(sys.argv[2])
    if sys.argv[1]=='pair':calculate(n)
    elif sys.argv[1]=='check':bind(br2.compute,sample=paired_sample)(METHODS,n)
