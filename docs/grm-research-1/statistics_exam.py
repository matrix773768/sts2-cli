"""Aggregate only complete signed packets; ties to independent per-structure integer totals."""
from keeper import *
from collections import Counter
def make_writer(live):
    def write(name,rows):
        if live:table(name,rows)
        else:put(D/('dress/recomputed/'+name+'.gz'),rows)
    return write
def packet(h,manifest,arm,seed,step,test='general'):
    f=h/'scored'/arm/str(seed)/str(step)/(test+'.npz')
    assert fh(f)==manifest[f.relative_to(h).as_posix()]
    return get_np(f)
def pct(a):
    return float(np.mean(a)*100) if np.size(a) else None
def transition(a,b):
    n=a.size;kept=int((a&b).sum());lost=int((a&~b).sum());new=int((~a&b).sum())
    return dict(n=n,pre=kept+lost,post=kept+new,retain=kept,lost=lost,gained=new,neither=n-kept-new-lost,conditional=100*kept/(kept+lost)if kept+lost else None,net=100*(new-lost)/n)
def interval(x):
    a,b=np.percentile(x,[2.5,97.5])
    return dict(lo=float(a),hi=float(b))
def paired_boot(delta):
    # input seeds x structures x independent worlds; resample worlds after binding pairs
    p=delta.mean(0)*100
    r=np.random.default_rng(299713)
    cluster=p.mean(-1)
    u=np.zeros(5000)
    for row in p:
        u+=row[r.integers(0,len(row),(5000,len(row)))].mean(1)
    u/=len(p)
    fam=r.choice(cluster,(5000,len(cluster))).mean(-1)
    omit=(cluster.sum()-cluster)/(len(cluster)-1)
    seeds=delta.mean((1,2))*100
    return dict(delta=float(cluster.mean()),world=interval(u),family=interval(fam),jackknife=[float(omit.min()),float(omit.max())],seeds=seeds.tolist(),up=int(np.sum(seeds>0)))
def partitions(rows):
    bucket=defaultdict(list)
    for i,(name,j,q,w,y)in enumerate(rows):bucket[name].append(i)
    return {k:np.array(v)for k,v in bucket.items()}
def collect(live):
    h,cfg=run_id(live);save=make_writer(live)
    proof=js(h/'validation.json')
    assert proof['signature']==fh(h/'audit-counts.gz')
    audit={(a,s,t,k,g):(x,n)for a,s,t,k,g,x,n in unpack(h/'audit-counts.gz')}
    versions=js(h/'scores.json')['files']
    seeds=cfg['seeds'];steps=cfg['steps'];arms=cfg['arms']
    z=bank(live);rows=general(z);groups=partitions(rows)
    corekeys=sorted(k for k in groups if k.startswith(('early|','late|')))
    coreidx=np.stack([groups[k]for k in corekeys])
    pairkeys=[k for k in groups if k.startswith('four|')]
    pairidx=np.stack([groups[k]for k in sorted(pairkeys)]).reshape(len(pairkeys),-1,4)
    pairpart={}
    for k,idx in zip(sorted(pairkeys),pairidx):
        for group_index,(r,marks) in enumerate(z['pairs'][k.split('|')[1]]):
            tag='signal' if marks[1][0]<0 else 'spare' if marks[1][1]==17 else 'column'
            pairpart.setdefault(tag,[]).append(idx[group_index])
    panels={'core':coreidx.flatten()}
    for k,ii in groups.items():
        if k.split('|')[0]!='four':panels.setdefault(k.split('|')[0],[]).extend(ii.tolist())
    panels.update(single_gap=np.concatenate([groups[k]for k in corekeys if '|two-'not in k]),two_gap=np.concatenate([groups[k]for k in corekeys if '|two-'in k]))
    tagrows=defaultdict(list)
    for i in panels['core']:
        k,_,q,w,y=rows[i]
        for tag in (REL[q.r],GUARD[q.g],DOMAIN[q.d],RED[q.f],('empty'if y==EMPTY else 'nonempty')):
            tagrows[tag].append(i)
    hist=[];trans=[];patterns=[];pars=[];effects=[];strata=[];pairs=[];reasons=[];end={};summary={};groupscores=[]
    for arm in arms:
        obs=[]
        for seed in seeds:
            history=[]
            for step in steps:
                v=packet(h,versions,arm,seed,step);hit=v['hit']
                history.append(hit)
                for g,ii in groups.items():
                    success=int(hit[ii].sum())
                    assert (success,len(ii))==audit.pop((arm,seed,step,'general',g))
                    groupscores.append(dict(arm=arm,seed=seed,step=step,group=g,hit=success,n=len(ii)))
                dev=dict(arm=arm,seed=seed,step=step)
                for g,ii in panels.items():
                    dev[g]=pct(hit[ii])
                main=coreidx.ravel()
                met=v['m'][main]
                for j,m in enumerate(('steps','reads','cells','work')):
                    dev[m]=float(met[:,j+2].mean())
                dev['legal']=pct(met[:,1]==0)
                dev['four']=pct(hit[pairidx].all(-1))
                # The core and its stage subsets have a common exact within-cell denominator.
                assert abs(dev['core']-pct(hit[coreidx].mean(1)))<1e-8
                hist.append(dev)
                for rc,n in Counter(map(int,met[:,1])).items():reasons.append(dict(arm=arm,seed=seed,step=step,code=rc,count=n))
                if step!=steps[-1]:continue
                for g,ii in tagrows.items():
                    strata.append(dict(arm=arm,seed=seed,cut=g,hit=int(hit[ii].sum()),n=len(ii)))
                for g,ii in [*zip(sorted(pairkeys),pairidx),*pairpart.items()]:
                    v0=hit[np.array(ii)]
                    pairs.append(dict(arm=arm,seed=seed,group=g,n=len(v0),changed=int(v0[:,:2].all(1).sum()),stable=int(v0[:,2:].all(1).sum()),four=int(v0.all(1).sum()),individual=int(v0.sum())))
            obs.append(history)
        u=np.array(obs)
        end[arm]=u[:,-1,:][:,coreidx]
        for panel in ('early','familiar','fresh'):
            hit=u[:,:,panels[panel]]
            for i in [*range(len(seeds)),None]:
                a=hit[i]if i is not None else hit.transpose(1,0,2).reshape(len(steps),-1)
                for first,second in sorted(set([(j,j+1)for j in range(len(steps)-1)]+[(0,len(steps)-1)])):
                    trans.append(dict(arm=arm,panel=panel,seed=seeds[i]if i is not None else 'all',first=steps[first],second=steps[second],**transition(a[first],a[second])))
            c=Counter(''.join(map(str,w.astype(int)))for w in hit.transpose(0,2,1).reshape(-1,len(steps)))
            for code,n in sorted(c.items()):
                patterns.append(dict(arm=arm,panel=panel,bits=code,count=n))
        summary[arm]={key:float(np.mean([r[key]for r in hist if r['step']==steps[-1] and r['arm']==arm]))for key in list(panels)+['steps','reads','cells','work','legal','four']}
    boot={}
    for a in arms[1:]:
        d=end[a].astype(float)-end['flat']
        boot[a]=paired_boot(d)
        for j,k in enumerate(corekeys):
            effects.append(dict(arm=a,structure=k,**transition(end['flat'][:,j],end[a][:,j])))
    for name,table1 in (('exam-by-seed',hist),('exam-cells',groupscores),('exam-transitions',trans),('exam-histories',patterns),('exam-paired',effects),('exam-slices',strata),('exam-interventions',pairs),('exam-failures',reasons)):save(name,table1)
    # Supports are never pooled across word, dose, model, stage, or seed.
    curves=[];subcurves=[];summary_adapt=[]
    for w in cfg['words']:
        sample=wordset(z,w)
        parts=partitions(sample)
        for arm in arms:
            for seed in seeds:
                for step in (steps[0],steps[-1]):
                    for n in cfg['doses']:
                        name='w%s-%d'%(w,n)
                        hits=packet(h,versions,arm,seed,step,name)['hit']
                        origin=unpack(code_path(h,arm,seed,step,name))
                        rate={}
                        for kind,u in parts.items():
                            total=(int(hits[u].sum()),len(u))
                            assert total==audit.pop((arm,seed,step,name,kind))
                            rate[kind]=pct(hits[u])
                        old=[v for key,v in rate.items()if key.startswith('old-early')]
                        five=['solo','other','score','cover','later']
                        vals=[rate[k]for k in five]
                        curves.append(dict(arm=arm,seed=seed,step=step,word=w,n=n,overall=np.mean(vals),common=np.mean(vals[:3]),old=np.mean(old),familiar=rate['old-familiar|seen'],**{k:rate[k]for k in five},**origin['meter'],elapsed_s=origin['elapsed'],setup_s=origin['setup']))
    assert not audit
    for a in arms:
        for step in (steps[0],steps[-1]):
            for n in cfg['doses']:
                subset=[x for x in curves if (x['arm'],x['step'],x['n'])==(a,step,n)]
                assert len(subset)==len(cfg['words'])*len(seeds)
                subcurves.append(dict(arm=a,step=step,n=n,**{k:float(np.mean([x[k]for x in subset]))for k in ['overall','common','solo','other','score','cover','later','old','familiar','steps','presentations','labels','elapsed_s','setup_s']}))
            seq=[x for x in subcurves if (x['arm'],x['step'])==(a,step)]
            for metric in ['overall','common']:
                summary_adapt.append(dict(arm=a,step=step,metric=metric,rates=[round(v[metric],4)for v in seq],minimum=next((v['n']for v in seq if v[metric]>=90),'NA')))
    save('exam-adapt',curves);save('exam-dose',subcurves)
    return dict(core_cells=len(coreidx),roots=int(coreidx.size),four=int(pairidx.size//4),seeds=seeds,stages=steps,arms=summary,improvement=boot,adaptation=summary_adapt,verified=proof['rows'])
if __name__=='__main__':
    assert sys.argv[1] in ('live','dress')
    live=sys.argv[1]=='live'
    with job('statistics-'+sys.argv[1]):
        summary=collect(live);h,cfg=run_id(live)
        if live:put('revealed.json',summary)
        else:put(h/'debug.json',summary)
        print('finished',summary['verified'])
