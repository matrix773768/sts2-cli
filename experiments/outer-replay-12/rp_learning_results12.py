"""Read only learning, pilot and development receipts. No confirmation inputs."""
from domain12 import *
from rp_table12 import *
from rp_second12 import dest
from rp_native12 import files,done
from stats12 import order_score,interval
from itertools import combinations

def curves():
    model=JOB/'model'
    f=model/'information.json.gz'
    z=fast(f)
    train=fast(model/'trained.json')
    assert train['inputs']==pin(f)
    records=[];summary=[]
    for r in train['rows']:
        v=fast(open_pin(r))
        arm=v['arm']
        assert v['dataset']==train['inputs'] and v['steps']==z['steps']
        assert len(v['curve'])==9 and v['examples']==len(z['arms'][arm])
        best=min(v['curve'],key=lambda x:x['dev']['cost'])
        assert [best['dev']['cost'],best['step']]==v['best']
        u=dict(arm=arm,seed=v['seed'])
        first=v['curve'][0];last=v['curve'][-1]
        summary.append(dict(**u,initial=v['initial'],selected=v['hash'],file_sha=v['selected']['sha256'],
             stream=v['schedule'],n=v['examples'],min_uses=v['uses'][0],max_uses=v['uses'][1],
             chosen_step=best['step'],initial_cost=first['dev']['cost'],chosen_cost=v['best'][0],
             last_cost=last['dev']['cost'],selected_switch=best['dev']['switch'],seconds=last['elapsed']))
        for c in v['curve']:
            row=dict(**u,step=c['step'],elapsed=c['elapsed'],selected=c['step']==v['best'][1])
            row.update(zip(['objective','absolute','centered','grad'],c['objective_abs_card_grad']))
            for kind in ('subset','dev'):
                vals=c[kind]
                assert len(vals['chosen'])==(min(v['examples'],1024) if kind=='subset' else len(z['dev']))
                row.update({kind+'_'+k:v0 for k,v0 in vals.items() if k!='chosen'})
            records.append(row)
    assert len({(t['arm'],t['seed']) for t in summary})==len(z['arms'])*3
    table('curves.csv',records)
    table('models.csv',summary)
    print('training',z['T'],z['steps'],len(summary),'initial selected',sum(x['chosen_step']==0 for x in summary),flush=True)

def noise():
    result=fast(dest('dev'))
    assert result['source']==pin(done('dev'))
    z=fast(JOB/'model/information.json.gz')
    split=defaultdict(list)
    rows=[]
    for q,(side,_,_) in zip(fast(files('dev'))['questions'],result['results'],strict=True):
        if side is None:
            assert q['id'] not in z['dev']
            continue
        assert q['id'] in z['dev']
        y,d=np.array(side).reshape(4,4,2).transpose(2,0,1)
        kind=q['enemy'].split('_')[-1]
        for skip in (False,True):
            pairs=[(i,3) for i in range(3)] if skip else list(combinations(range(3),2))
            paired=np.mean([np.var(y[i]-y[j],ddof=1) for i,j in pairs])
            independent=np.mean([np.var(y[i],ddof=1)+np.var(y[j],ddof=1) for i,j in pairs])
            signal=np.mean([np.mean(y[i]-y[j])**2 for i,j in pairs])-paired/4
            concord=np.mean([order_score(y[:,i],y[:,j],skip) for i,j in combinations(range(4),2)])
            row=dict(seed=q['seed'],enemy=q['enemy'],id=q['id'],skip=skip,act=q['act'],all_dead=bool(d.all()),
                 paired=paired,independent=independent,diff=paired-independent,est_signal=signal,concord=concord)
            rows.append(row)
            for label in ('all',kind):split[label,skip].append(row)
    table('dev_noise.csv',rows)
    summary=[]
    for (name,skip),items in split.items():
        fields=['paired','independent','diff','est_signal','concord','all_dead']
        worlds=defaultdict(list)
        for t in items:worlds[t['seed']].append([float(t[f]) for f in fields])
        a=np.stack([np.mean(worlds[k],0) for k in sorted(worlds)])
        ci=interval(a)
        summary.append(dict(tier=name,skip=skip,n=len(items),worlds=len(worlds),
                             **dict(zip(fields,a.mean(0))),ci={k:ci[:,j].tolist() for j,k in enumerate(fields)}))
    emit('noise.json',summary)
if __name__=='__main__':
    gate(0,False)
    curves()
    noise()
