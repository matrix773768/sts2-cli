"""Independent reconstruction of F11 and F12 exposures. No re-fitting."""
from measures12 import *
def old_scores():
    import net11,torch
    torch.set_num_threads(1)
    source=old.W/'tensors/main'
    d={f.stem[4:]:torch.from_numpy(np.load(f)) for f in source.glob('dev_*.npy')}
    assert len(d['info'])
    rows0=rows(A/'LEARNING.csv')
    assess=[]
    for row in rows0:
        name=row['key']
        if name.startswith(('bounded','pilot')):continue
        rec=read(old.H/f'models/{name}.json')
        assert digest(old.H/f'models/{name}.pt')==rec['sha']==row['sha']
        with torch.inference_mode():
            m=net11.load(rec)
            preds=torch.cat([m(d['cx'][s],d['cz'][s],d['qs'][s])[0]for s in torch.arange(len(d['info'])).split(64)]).numpy()
        bins=defaultdict(list);plan=[];pair=[]
        for i,(r,a,col,j,t,n,nt)in enumerate(d['info'].numpy()):
            v=80*(float(preds[i,int(t)])-float(d['Y'][i,0]))
            if not t:plan.append(abs(v))
            if not j:
                if bins[r,col]:pair.append(abs(v-bins[r,col][0]))
                bins[r,col].append(v)
        metrics=[st.fmean(plan),st.fmean(pair)]
        assert max(abs(u-float(row[k]))for u,k in zip(metrics,('plan','pair')))<.0002
        assess.append([name,rec['chosen'],*metrics,rec['seconds']])
    print(len(assess),'historical cold fits')
    save(W/'review/old.json',dict(assess=assess,missing=['noZ','td'],code=digest(F11/'fit11.py'),history=digest(W/'history.json')))
def verify_runs():
    base=W/'inputs/value_train'
    keys=read(base/'keys.gz')
    stats0=[]
    for run in read(W/'review/training.json'):
        label=run['run'];p=W/f'models/{label}';rec=read(p/'run.json')
        check=read(p/'used.gz');cfg=rec['cfg']
        assert digest(p/'value.pt')==run['weights_sha256'] and sig(cfg)==run['config_sha256']
        roots=defaultdict(list);reps=defaultdict(list)
        donors=sorted(set(v[2]for v in keys),key=lambda v:sig([12031,'dose',v]))
        keep=set(donors[:50])if cfg['dose']=='half'else set(donors)
        pool=np.array([j for j,d in enumerate(keys) if d[2]in keep])
        natural=np.array([i for i in pool if keys[i][1]=='N']);plan=np.array([i for i in pool if keys[i][1]!='T'])
        for i in pool:
            k,g,donor,r,a,u,n,s=keys[i]
            if n:continue
            roots[g,r,u].append(i)
            reps[g,r,a,s].append(i)
        tuples=np.array([[r[0],i]for r in roots.values()for i in r[1:]])
        var=np.array([r[0]for r in reps.values()if len(r)>1])
        assert set(var)<=set(pool)and set(tuples.ravel())<=set(pool)
        seed=cfg['seed'];gen=np.random.default_rng(seed);chunks=[]
        for i in range(cfg['steps']):
            pair=tuples[gen.integers(len(tuples),size=12)].ravel()
            repeated=var[gen.integers(len(var),size=8)]
            draw=lambda x,n:x[gen.integers(len(x),size=n)]
            chunks.append(np.r_[pair,draw(natural,12),draw(plan,8),draw(pool,12),repeated])
        chunks=np.concatenate(chunks)
        assert hashlib.sha256(chunks.tobytes()).hexdigest()==rec['order']
        assert sorted(set(chunks))==sorted(check['value'])
        assert rec['exposure']==Counter(keys[i][1]for i in chunks)
        seen=Counter();p4={}
        for phase,n in enumerate([cfg['pre'],cfg['steps']]):
            if phase and not cfg['retain']:continue
            rng=np.random.default_rng(8000+seed+1000*phase)
            for j in range(n):
                seen.update(('A',i)for i in rng.integers(5251,size=40))
                for k in rng.integers(144,size=12):
                    if cfg['arm']!='noP4':
                        seen['P',k*2]+=1;seen['P',k*2+1]+=1
                        p4.setdefault(int(k),[phase,j+1])
        if cfg['w']:seen.update(('W',i)for i in np.random.default_rng(18000+seed).integers(6252,size=24*cfg['pre']))
        assert seen=={(a,i):n for a,i,n in check['aux']}
        if cfg['arm']=='TD':assert rec['teacher']==digest(W/f'models/KB_{seed}_full/value.pt')
        stats0.append(dict(run=label,orders=rec['order'],pool=len(pool),exposure=rec['exposure'],pair_draws=p4,
                    aux=int(sum(seen.values())),unique=len(set(chunks)),donors=len(keep),selected=run['selected']))
    save(W/'review/sampling.gz',stats0)
    print('exposure verified',len(stats0))
def auxiliary():
    obs=read(W/'offline/w.gz')
    ref=read(W/'witness_dev.json')
    assert {x['root'] for x in ref}=={x['root']for x in obs['results']}
    hits={(k,m):t for k,m,t,s in obs['cold']};d=defaultdict(Counter);present=Counter()
    for r in obs['results']:
        for name,run in r['results'].items():
            success=run['first_cost']!=None
            assert success==((r['root'],name)in hits)
            assert success==(run['tries'][-1][-1]in r['hits'])
            if success:
                seq=[];j=run['tries'][-1][-1]
                while j:
                    parent,a,_=next(x for x in run['tries']if x[2]==j)
                    seq.insert(0,a);j=parent
                assert hits[r['root'],name]==r['prefix']+seq
            d[name].update(n=1,multi=r['multi'],top1=run['rank']==1,top4=run['rank']<=4,success=success,
                    success4=success and run['first_cost']<=4,edges=len(run['tries']),firstcost=run['first_cost']or 0,
                    failed_budget=not success and len(run['tries'])==12,failed_empty=not success and len(run['tries'])<12,
                    pending=sum(int(x[1])for x in run['calls']))
        present[r['q'][0]]+=1
    probes=read(W/'review/chance.gz')['active']
    emitted=sum(bool(b['W']) for p in probes for b in p['branches'])
    multiple=sum(len(set(b['W'][0][0] for b in p['branches']if b['W']))>1 for p in probes)
    assert emitted>0 and d['requery']['pending']>0
    print('W',d,present,emitted,multiple)
    save(W/'review/action.json',dict(results=d,types=present,after_reveal=emitted,changed=multiple))
if __name__=='__main__':
    for f in sys.argv[1:]:globals()[f]()
