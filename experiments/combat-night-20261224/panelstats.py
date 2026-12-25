"""Paired eight-cell combat panel and cluster bootstrap. Equal cells, actual donors.
Repeat use only describes these development records. Outputs are not an independent test."""
from nbase import *
from ncp import csvtext
import statistics
import numpy as np
ROOT=T/'fixed'
DELTAS=['hp','rescued_net','saved_potions','policy_ms','worker_s','steps']
def get(p):
    z=read(p/'verified.json')
    assert z['done']==fh(p/'done.gz') and z['results']==fh(p/'matrix.gz')
    cfg=read(p/'spec.json');m=read(p/'done.gz')
    assert m['spec']==fh(p/'spec.json')
    entries=defaultdict(dict)
    for a in read(p/'matrix.gz'):
        assert a['arm'] not in entries[a['rank']]
        entries[a['rank']][a['arm']]=a
    assert len(entries)==cfg['count']
    for i,k in entries.items():
        assert list(sorted(k))==list(sorted(cfg['arms']))
        for t in ['origin','cell','entry','master','entry_hp','j','rank']:
            assert len({a[t]for a in k.values()})==1
    return cfg,entries
def interval(v,names):
    v=np.asarray(v)
    if not len(v):return {}
    b=np.nanpercentile(v,[2.5,97.5],axis=0,method='linear')
    return {s:[float(a),float(c)]for s,a,c in zip(names,*b)}
def aggregate(m,d,x,seed,repeats):
    worlds=set(m);cells=sorted(set(d));size=len(worlds)
    i={k:j for j,k in enumerate(sorted(worlds))};j={k:t for t,k in enumerate(cells)}
    ix=[i[w]for w in m];jx=[j[s]for s in d]
    X=np.zeros((size,len(j),len(DELTAS)+1))
    np.add.at(X,(ix,jx),np.column_stack((np.ones(len(m)),x)))
    def cells_mean(s):
        return (s[...,1:]/s[...,:1])
    per_world=cells_mean(X.sum(axis=1))
    base=cells_mean(X.sum(axis=0))
    boot=np.random.default_rng(seed)
    log=defaultdict(list);ng=0
    if repeats:
        for start in range(0,repeats,200):
            k=min(repeats-start,200);idx=boot.integers(size,size=(k,size))
            weights=np.bincount((idx+np.arange(k)[:,None]*size).ravel(),minlength=k*size).reshape(k,size).astype(float)
            a=(weights@X.reshape(size,-1)).reshape(k,len(j),-1)
            log['world'].extend(weights@per_world/size)
            ok=np.all(a[...,0]>0,axis=1)
            ng+=int((~ok).sum())
            log['main'].extend(cells_mean(a[ok]).mean(axis=1))
            for q,c in enumerate(cells):
                z=a[:,q];log[c].extend(cells_mean(z[z[:,0]>0]))
    return dict(n=len(m),donors=size,cells=len(cells),all_cells=(len(cells)==8),main=dict(zip(DELTAS,base.mean(axis=0).tolist())),
        world=dict(zip(DELTAS,per_world.mean(axis=0).tolist())),by_cell={c:dict(zip(DELTAS,base[q].tolist())) for q,c in enumerate(cells)},
        draws=repeats,seed=seed,main_empty=ng,intervals={c:interval(z,DELTAS)for c,z in log.items()})
def table(v):
    a=Counter(x['master']for x in v)
    return dict(n=len(v),donors=len(a),per_donor=len(v)/len(a),max_reuse=max(a.values()),encounters=len({x['enc']for x in v}))
def arm_metrics(v):
    info=table(v);cases=[x for x in v if x['full']]
    m=len(cases);summary={'unresolved':len(v)-m}
    for name in ['win','loss','drink','cost','cpu','wall','service','actions','steps','crows','ccalls','decisions',
                 'd','b','c','proposed','reached','accepted','tie','invalid','source_steps']:
        vals=[x[name]for x in cases]
        summary[name]=sum(vals)/m if vals else None
    for name in ['loss','cost','cpu','wall','service']:
        vals=[x[name]for x in cases]
        if vals:summary[name+'_50'],summary[name+'_95']=np.quantile(vals,[.5,.95]).tolist()
        else:summary.update({name+'_50':None,name+'_95':None})
    summary.update(deaths=sum(1-x['win']for x in cases),potion_count=sum(x['drink']for x in cases),
        work_ms=sum(x['restore'][1]for x in cases)/1e6,work_from=sum(x['restore'][0] for x in cases),
        work_steps=sum(x['source_steps']-x['restore'][0]for x in cases))
    return info|summary
def classify(x):
    yield 'all'
    yield 'cell/'+x['cell']
    yield 'enc/'+x['cell']+'/'+x['enc']
    source=x['origin']
    yield 'source/'+source
    yield 'donor/'+source+('/survived' if x['donor_win'] else '/last_death')
    yield 'policy/'+source+'/'+str(x.get('stratum','unresolved'))
    yield 'stage/'+x['cell'].split('.')[0]
    yield 'first' if x['order']==0 else 'later'
def row(a,b):
    assert a['master']==b['master'] and a['entry']==b['entry'] and a['enc']==b['enc']
    return dict(rank=a['rank'],master=a['master'],j=a['j'],cell=a['cell'],enc=a['enc'],origin=a['origin'],
        base=a['arm'],test=b['arm'],ref_win=a['win'],win=b['win'],ref_loss=a['loss'],loss=b['loss'],ref_drink=a['drink'],
        drink=b['drink'],hp=a['loss']-b['loss'],rescued_net=b['win']-a['win'],saved_potions=a['drink']-b['drink'],
        policy_ms=(b['cost']-a['cost'])/1e6,worker_s=(b['cpu']-a['cpu'])/1e9,steps=b['steps']-a['steps'],
        donor_win=a['donor_win'],same=int(a['tape']==b['tape']),from1=a['origin_run'],from2=b['origin_run'],stratum=a['stratum'],order=b['order'])
def pair_group(v):
    return table(v)|{k:sum(x[k] for x in v)/len(v)for k in DELTAS+['same']}|dict(better=sum(x['hp']>0 for x in v),
        worse=sum(x['hp']<0 for x in v),plus=sum(x['rescued_net']==1 for x in v),minus=sum(x['rescued_net']==-1 for x in v),
        ref_deaths=sum(not x['ref_win']for x in v),test_deaths=sum(not x['win']for x in v),sum_HP=sum(x['hp'] for x in v))
def summarise(v,f):
    groups=defaultdict(list)
    for x in v:
        for t in classify(x):groups[t].append(x)
    return {t:f(g)for t,g in sorted(groups.items())}
def sensitivity(v):
    def val(rows):
        h=defaultdict(list)
        for x in rows:h[x['cell']].append(x['hp'])
        return None if len(h)!=8 else sum(sum(r)/len(r)for r in h.values())/8
    groups=defaultdict(list)
    for x in v:groups[x['enc']].append(x)
    contribution={n:sum(x['hp']for x in rows)for n,rows in groups.items()}
    chosen=max(sorted(contribution),key=contribution.get)
    return dict(largest=chosen,count=len(groups[chosen]),sum=contribution[chosen],excl=val(x for x in v if x['enc']!=chosen))
def timing(p,cfg):
    meta=read(p/'done.gz')
    durations=Counter();finish=[];records=0;paid=0;missing=0
    for h,dig in meta['costs'].items():
        f=p/'meter'/h;assert fh(f)==dig
        a=read(f)
        for k in ['cpu','used','total','work']:durations[k]+=a[k]
        if a.get('async_loss'):missing+=len(a['new'])
        finish+=a['new']
        records+=sum(s[1]for s in a['new'])
    paid=records-read(p/'verified.json')['unresolved']
    assert cfg['cached']+records==cfg['count']*len(cfg['arms'])
    return dict(new=records,qualified=paid,no_meter=missing,reused=cfg['cached'],seconds=durations,groups=len(finish),
          rate=paid/durations['work'] if paid and not missing else None,rate_job=paid/durations['total'] if paid and not missing else None,
          donor_p95=float(np.quantile([s[3]for s in finish],.95))if finish and not missing else None)
def analyze(p,dest=None,repeats=4096,refs=None):
    cfg,entries=get(p);arms=list(cfg['arms']);dest=dest or p/'paired'
    refs=refs or [n for n in ['P','W']if n in arms] or [arms[0]]
    cols=[];groups=[];scores={};cases=[]
    for name in arms:
        rows=summarise([e[name]for e in entries.values()],arm_metrics)
        cols.extend(dict(arm=name,group=q,**z)for q,z in rows.items())
    for a in refs:
        for b in arms:
            if b==a or a=='W' and b=='P':continue
            known=[row(e[a],e[b])for e in entries.values()if e[a]['full'] and e[b]['full']]
            bad=[dict(i=i,hp=e[a]['entry_hp'])for i,e in entries.items() if not(e[a]['full'] and e[b]['full'])]
            assert len(known)+len(bad)==len(entries)
            if not known:continue
            v=aggregate([x['master']for x in known],[x['cell']for x in known],np.array([[x[k] for k in DELTAS] for x in known]),
                        241225+len(entries),repeats)
            # If an arm is unresolved report both the partial comparison and identification gap.
            # No unverified upper bound on possible post-healing HP is assumed.
            s=summarise(known,pair_group)
            groups.extend(dict(base=a,test=b,group=q,**z)for q,z in s.items())
            scores[a+'-'+b]=dict(summary=v,remove=sensitivity(known),missing=bad,point_only=bool(bad))
            cases+=known
            print(p.name,a,b,len(known),v['donors'],*[round(v['main'][k],4)for k in DELTAS],
                   'CI',v['intervals'].get('main',{}).get('hp'),s['all']['plus'],s['all']['minus'],flush=True)
    put(dest/'arms.csv',csvtext(cols));put(dest/'pairs.gz',cases);put(dest/'slices.csv',csvtext(groups) if groups else '')
    prices=timing(p,cfg)
    put(dest/'main.json',dict(scores=scores,at_run=p.name,arms=arms,inputs=fh(p/'verified.json'),time=prices,code=fh(Path(__file__))))
    print(p.name,prices)
if __name__=='__main__':
    analyze(ROOT/sys.argv[1],repeats=int(sys.argv[2])if len(sys.argv)>2 else 4096)
