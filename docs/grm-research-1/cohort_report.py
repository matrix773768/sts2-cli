"""Paired-seed reporting and two-level sensitivity. Rerunning is idempotent on the same full set."""
from number_cohort import *
def primary(z):
    return float((z[:,0].mean()+z[:,1].mean())/2)
def parse(files,expected,full):
    data=check_lock()
    spec,indices,x,y=data
    groups=sorted({(u,v) for u,v,t,i in spec})
    table0=[];detail=[];cells=[];inputs={};ledger=[]
    for arm,seed in files:
        if not (OUT/f'{arm}-{seed}/done.json').is_file():
            assert not full,(arm,seed)
            continue
        d=OUT/f'{arm}-{seed}'
        reports=js(d/'done.json')
        assert [(j['step'],j['width'],j['n'])for j in reports]==conditions(arm)
        for r in reports:
            step,width,n=r['step'],r['width'],r['n']
            path=d/f'{step}-{width}-{n}.npz'
            assert fh(path)==r['sha']
            z=get_np(path)
            key=(arm,step,width,n)
            inputs.setdefault(key,{})[seed]=z['ok']
            row=dict(arm=arm,seed=seed,step=step,width=width,n=n)
            ledger.append(dict(**row,instances=len(spec),slots=r['slots'],inference=r['inference'],eligible=r['eligible'],gpu=r['gpu']))
            for layer,kind in groups:
                whole=np.array([j for j,u in enumerate(spec)if u[:2]==[layer,kind]])
                counts=dict(rows=len(whole),fit=z['match'][whole].sum(),ok=z['ok'][whole].sum(),normal=z['normal'][whole].sum(),wide=z['wide'][whole].sum(),num=z['count'][whole].sum(),bind=z['dep'][whole].sum(),move=z['move'][whole].sum(),change=z['change'][whole].sum(),stable=z['fixed'][whole].sum(),pair=z['pairs'][whole].sum(),mae=z['mae'][whole].mean())
                table0.append(dict(**row,level=layer,kind=kind,**counts))
                if n==16 and width==4:
                    for v in whole.reshape(-1,16):
                        hid=spec[v[0]][2]
                        assert all(spec[i][2]==hid for i in v)
                        cells.append(dict(**row,level=layer,kind=kind,form=hid,correct=z['ok'][v].sum(),fit=z['match'][v].sum(),roots=16))
    if full:
        table('cohort-stats',table0);table('cohort-cost',ledger);table('cohort-detail',cells)
    primary_idx=[np.array([i for i,z in enumerate(spec)if z[:2]==t]).reshape(-1,16)for t in [[4,'novel'],[5,'long']]]
    for key,all_out in inputs.items():
        scores=[]
        for seed,v in all_out.items():
            a=[v[u]for u in primary_idx]
            scores.append((a[0].mean()+a[1].mean())/2)
            detail.append(dict(arm=key[0],seed=seed,step=key[1],width=key[2],n=key[3],k4=int(a[0].sum()),n4=a[0].size,k5=int(a[1].sum()),n5=a[1].size,mean=scores[-1]))
        if key[2:]==(4,16):print(key,len(scores),round(np.mean(scores),5))
    if full:table('cohort-seeds',detail)
    pairs=[];leave=[]
    for tag,other in [('learn','cohere'),('learn','profile'),('learn','raw'),('extend','learn'),('profile','correlation')]:
        main=(tag,conditions(tag)[0][0],4,16)
        alt=(other,conditions(other)[0][0],4,16)
        if main not in inputs or alt not in inputs:continue
        ids=[i for i in expected if i in inputs[main] and (0 if other in BASIC else i)in inputs[alt]]
        if not ids:continue
        a=np.array([inputs[main][seed]for seed in ids],np.int32)
        b=np.array([inputs[alt][0 if other in BASIC else seed]for seed in ids],np.int32)
        rng=np.random.default_rng(773844)
        group_b=np.zeros(5000);world_b=group_b.copy()
        effect=(a-b).mean(0)
        paired=np.zeros(len(ids))
        for ix0 in primary_idx:
            unit=effect[ix0]
            paired+=(a[:,ix0]-b[:,ix0]).mean((1,2))*.5
            m=len(ix0)
            group_b+=unit.mean(1)[rng.integers(m,size=(5000,m))].mean(1)*.5
            rr=rng.integers(16,size=(5000,m,16))
            world_b+=unit[np.arange(m)[None,:,None],rr].mean((1,2))*.5
        for ix0,rest in [primary_idx,primary_idx[::-1]]:
            for k in range(len(ix0)):
                avg=(effect[np.delete(ix0,k,0)].mean()+effect[rest].mean())*.5
                leave.append(dict(arm=tag,other=other,k=spec[ix0[k,0]][0],form=spec[ix0[k,0]][2],removed=avg))
        u=np.concatenate([ix.flatten()for ix in primary_idx])
        pairs.append(dict(arm=tag,other=other,seeds=len(ids),n=a[:,u].size,delta=paired.mean(),positive=(paired>0).sum(),minimum=paired.min(),maximum=paired.max(),gain=(a[:,u]>b[:,u]).sum(),loss=(a[:,u]<b[:,u]).sum(),world_low=np.percentile(world_b,2.5),world_high=np.percentile(world_b,97.5),family_low=np.percentile(group_b,2.5),family_high=np.percentile(group_b,97.5)))
    if full:
        table('cohort-paired',pairs);table('cohort-removed',leave)
        put('cohort-accounted.json',dict(conditions=len(ledger),predictions=sum(r['instances']for r in ledger),seeds=expected,hash=fh('number-lock.json')))
if __name__=='__main__':
    final=sys.argv[1]=='final'
    ids=[int(i)for i in sys.argv[2:]]or list(IDS)
    files=[(k,t)for k in ARMS for t in ([0]if k in BASIC else ids)]
    with job('cohort-analysis-'+sys.argv[1]):parse(files,ids,final)
