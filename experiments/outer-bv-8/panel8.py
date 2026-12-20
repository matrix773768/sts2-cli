"""Prospective same-key assay panel, plus isolated complete suffix test."""
from bv import *
from produce8 import pinned
import active,draw,public8 as pub,labels8,branch,harvest
from evidence8 import *
from itertools import combinations
from collections import Counter
def identities():
    import model8
    return [*map(str,model8.SEEDS),'ensemble']
def forecast(phase,plan,reader):
    parents={a['seed']:a for b in plan['blocks'] for a in draw.raw(phase,b)}
    rows=[]
    for t in plan['tasks']:
        a=parents[t['seed']]
        p,states,requests,law=draw.bind(t,a)
        targets=pub.targets(p)
        enemy=targets[0] if t['target']=='O' else requests[0][0]['enc']
        assert t['target']=='O' or all(q[0]['enc']==enemy for q in requests)
        xs=[labels8.features(dict(x,boss=t['boss']),t['t'],pub.history(a['world'],t['step'])) for x in states]
        n,_,_=reader.estimate(xs,targets)
        pick=None
        if t['kind']=='A':
            r=next(r for r in pub.candidates(a) if r['step']==t['step'])
            pick=r['ov']['base']
            assert [c['id'] for c in r['ov']['candidates']]==list(range(4))
            assert [pub.fingerprint(k) for k in pub.post(r)]==[pub.fingerprint(k) for k in states]
        rows.append(dict(group=t['group'],pred=n[:,:,targets.index(enemy),:].tolist(),base=pick,enemy=enemy,
                         fingerprints=[pub.fingerprint(k) for k in states]))
    return dict(model=reader.identity,plan=sig(plan),predictions=rows)
def panel(n,units,rep):
    from scoring import Reader
    assert n%64==0 and rep in (8,16) and 0<n<=len(roles()['panel'])
    plan=draw.plan('panel',0,list(range(0,n,64)),units,0,rep=rep,split=True)
    path=U/'predictions/panel.gz'
    reader=Reader('main')
    assert reader.identity==load(OUT/'trained.json')['frozen']
    if not path.exists():
        assert not (U/'singles/panel').exists()
        save(path,forecast('panel',plan,reader))
    pred=load(path)
    assert pred['plan']==sig(plan) and pred['model']==reader.identity
    lock=OUT/'panel-lock.json'
    if not lock.exists():
        put(lock,dict(n=n,units=units,rep=rep,physical=plan['planned'],model=reader.identity,plan=pred['plan'],
            at=stamp(),elapsed=elapsed(),predictions=digest(path),keys=plan['keyN']))
    assert digest(path)==load(lock)['predictions']
    print('locked',plan['planned'],stamp(),flush=True)
    import rescue8
    rescue8.batch('panel',[plan],size=30 if rep==8 else 16)
def objective(mu,legacy):
    tied=np.flatnonzero(mu==mu.min()).tolist()
    return legacy if legacy in tied else tied[0]
def measure(t,pred,rec,mock=False):
    z=rec['rows'];n=t['rep']
    assert len(z)==n and (mock or n in [8,16])
    if mock:z=z+z;n=2
    mu=np.asarray(pred['pred'])
    assert mu.shape==(3,len(t['paths']),3)
    hp=np.array([[w['net'] for w in f] for f in z],float)
    dead=np.array([[1-int(w['win']) for w in f] for f in z],float)
    assert hp.shape==(n,mu.shape[1])
    assert all([w['build'] for w in f]==pred['fingerprints'] for f in z)
    y=hp.mean(0)
    folds=hp.reshape(2,n//2,-1).mean(1)
    g=dict(seed=t['seed'],step=t['step'],group=t['group'],kind=t['kind'],act=t['act'],stage=draw.segment(t['t']),
        enemy=pred['enemy'],target=t['target'],region=t['region'],rep=n,base=pred['base'],distance=t.get('distance'),
        y=y,folds=folds,death=dead.mean(0),frequency=Counter(row[0]['enemy'] for row in z),measures={})
    for name,v in zip(identities(),[*mu,mu.mean(0)],strict=True):
        x=v[:,0]
        r=dict(net=x.tolist(),death=v[:,1].tolist(),mae=abs(x-y).mean(),mse=((x-y)**2).mean(),brier=((v[:,1]-dead)**2).mean(),
               sample_mae=abs(x-hp).mean(),sample_mse=((x-hp)**2).mean())
        if len(y)>1:
            centered=x-x.mean()-y+y.mean()
            m=objective(x,pred['base'])
            metrics=[]
            for i in [0,1]:
                ex=folds[1-i]
                b=objective(folds[i],pred['base'])
                metrics.append(dict(model=ex[m],reference=ex[b],uniform=ex.mean(),same_pick=int(m==b),
                    member_of_best=int(folds[i,m]==folds[i].min()),gain_random=ex.mean()-ex[m],gain_reference=ex[b]-ex[m],
                    gain_crossfit=ex.mean()-ex[b]))
                if t['kind']=='A':
                    q=metrics[-1]
                    q.update(gain_skip=ex[3]-ex[m],gain_legacy=ex[pred['base']]-ex[m],changed=int(m!=pred['base']),skip=int(m==3))
            r.update(centered_mae=abs(centered).mean(),centered_mse=(centered**2).mean(),choice=m,
                **{k:np.mean([c[k] for c in metrics]) for k in metrics[0]})
        g['measures'][name]=r
    return g
def contrasts(groups,name):
    rows=[]
    for g in groups:
        mu=g['measures'][name]['net'];fold=g['folds']
        for m,(x,y) in enumerate(combinations(range(4),2)):
            d=g['distance'][m] if g['kind']=='C' else int(y==3)
            diff=mu[y]-mu[x]
            for i in range(2):
                a,b=fold[i][y]-fold[i][x],fold[1-i][y]-fold[1-i][x]
                rows.append(dict(seed=g['seed'],category=d,diff=diff,gold=b,split=a,gain=np.sign(diff)*b,
                    gain_ref=np.sign(a)*b,err=abs(diff-b),agree=int(np.sign(diff)==np.sign(b)),zero=int(b==0),
                    sign=(int(diff*b>0) if b!=0 and diff!=0 else None),refsign=(int(a*b>0) if b!=0 and a!=0 else None)))
    result={}
    for cat,values in sorted(group(rows,lambda q:q['category']).items()):
        result[str(cat)]=dict(pairs=len(values)//2,**{k:cluster(values,lambda r:r[k]) for k in
                   ['gain','gain_ref','err','agree','zero','sign','refsign']})
    return result
def summarize(groups):
    out={}
    for kind,rows in group(groups,lambda g:g['kind']).items():
        out[kind]={}
        split=dict(act=lambda g:g['act'],stage=lambda g:g['stage'],target=lambda g:g['target'],enemy=lambda g:g['enemy'])
        for key,b in subsets(rows,split):
            row=out[kind][key]=dict(worlds=len(set(g['seed'] for g in b)),groups=len(b),coverage=sum((Counter(g['frequency']) for g in b),Counter()),models={})
            for model in identities() if key=='all' else ['ensemble']:
                ms=[g['measures'][model] for g in b]
                avg={k:np.mean([q[k] for q in ms]) for k in ms[0] if k not in ['net','death','choice']}
                for k in ['','centered_','sample_']:
                    if k+'mse' in avg:avg[k+'rmse']=np.sqrt(avg.pop(k+'mse'))
                p=np.array([q['death'] for q in ms]);y=np.array([g['death'] for g in b])
                death=error(y,p,np.ones_like(y,bool),True,key=='all')
                death.pop('brier');death['physical_brier']=avg['brier']
                row['models'][model]=dict(avg,death_frequency=death)
                if key=='all':
                    stats=['mae','brier']
                    if kind!='B':stats+=['centered_mae','gain_random','gain_reference']
                    if kind=='A':stats+=['gain_skip','gain_legacy']
                    row['models'][model]['cluster']={k:cluster(b,lambda g:g['measures'][model][k]) for k in stats}
                    if kind!='B':row['models'][model]['pairs']=contrasts(b,model)
    return out
def results():
    import corpus
    f=U/'predictions/panel.gz'
    info=load(OUT/'panel-lock.json');pred=load(f)
    assert digest(f)==info['predictions'] and pred['model']==info['model']==load(OUT/'trained.json')['frozen']
    assert sig(load(draw.path_of('panel',0)))==pred['plan']
    rows=[]
    for p,(t,d,h) in zip(pred['predictions'],corpus.plan_inputs('panel',0),strict=True):
        assert t['group']==p['group'] and t['protocol']=='N' and info['rep']==t['rep']
        if h['passed']:rows.append(measure(t,p,d))
    filecheck(U/'analysis/panel.gz',rows)
    out=summarize(rows)
    filecheck(OUT/'panel.json',out)
    print('panel',[(k,v['all']['groups'],v['all']['models']['ensemble']['mae']) for k,v in out.items()],flush=True)
def forecast_branch(phase,z,reader):
    records=[]
    for x in z['roots']:
        a=load(U/phase/f"{x['seed']}-L.gz")
        row=next(r for r in pub.candidates(a) if r['step']==x['step'])
        meta=next(m for m in a['query'] if m['step']==x['step'])
        q=pub.query(a['world'],row,meta)
        assert sig(q)==x['query']
        rec=reader.choose(q,'L')
        assert rec['choice']==x['action'] and rec['ids']==list(range(4))
        records.append(dict(root=x,forecast=rec))
    return records
def diagnostic():
    from scoring import Reader
    phase='diagnostic'
    reader=Reader('main')
    assert reader.identity==load(OUT/'trained.json')['frozen']
    b=branch.plan(phase,[0,64],32)
    path=U/'predictions/diagnostic.gz'
    if not path.exists():
        assert not (U/'branch-diagnostic').exists()
        save(path,forecast_branch(phase,b,reader))
    lock=OUT/'diagnostic-lock.json'
    if not lock.exists():
        put(lock,dict(roots=len(b['roots']),model=reader.identity,forecast=digest(path),plan=sig(b),t=stamp()))
    assert digest(path)==load(lock)['forecast'] and sig(b)==load(lock)['plan']
    branch.batch(phase,[b])
    assess_branch(phase,load(path))
def assess_branch(phase,choices):
    rows=[]
    for r,v in zip(choices,load(U/'branch-verified'/phase/'00000.gz'),strict=True):
        x=r['root'];m=r['forecast']
        assert v['root']==x
        j=x['step'];s=x['seed']
        obs=[]
        for i,e in enumerate(v['ends']):
            a=load(U/e['file']);w=a['world']
            assert a['signature']==e['signature'] and w['tape'][j]==i and sig(w['tape'][:j])==x['prefix']
            act=x['act']
            y=labels8.future(a,next(q for q in w['rows'] if q['step']==j))
            obs.append(y[20 if act==1 else 19])
        probs=np.asarray(m['future'])[:,:,(20 if act==1 else 19)]
        for name,p in zip(identities(),[*probs,probs.mean(0)],strict=True):
            b=x['action'];q=m['picks']['P']
            pick=objective(-p,b)
            rows.append(dict(seed=s,step=j,stage=draw.segment(x['t']),act=act,actual=obs,pred=p.tolist(),model=name,
                legacy=b,chosen=pick,progress=q,predskip=int(pick==3),Pskip=int(q==3),match=int((q==3)==(pick==3)),
                complete=int(None not in obs)))
    out={}
    for name,allrows in group(rows,lambda x:x['model']).items():
        out[name]={}
        for k,grp in subsets(allrows,dict(act=lambda x:x['act'],stage=lambda x:x['stage'])):
            done=[r for r in grp if r['complete']]
            if not done:continue
            y,p=[np.array([r[v] for r in done]) for v in ['actual','pred']]
            hit=np.sign(p[:,:3]-p[:,3:])*(y[:,:3]-y[:,3:])
            def gain(r,k):return r['actual'][r['chosen']]-r['actual'][r[k]]
            out[name][k]=dict(roots=len(grp),complete=len(done),differ=int((y.min(1)!=y.max(1)).sum()),
                    brier=((p-y)**2).mean(),skip_brier=((p[:,3]-y[:,3])**2).mean(),take_brier=((p[:,:3]-y[:,:3])**2).mean(),
                    take_minus_skip=(y[:,:3]-y[:,3:]).mean(),pred_delta=(p[:,:3]-p[:,3:]).mean(),skip_won=y[:,3].sum(),
                    direction=[int((hit==j).sum()) for j in [-1,0,1]],Pskip=sum(r['Pskip'] for r in done),
                    future_skip=sum(r['predskip'] for r in done),agreement=sum(r['match'] for r in done),
                    future_vs_P=cluster(done,lambda r:gain(r,'progress')),future_vs_L=cluster(done,lambda r:gain(r,'legacy')))
    if phase=='diagnostic':
        filecheck(OUT/'diagnostic.json',out)
        filecheck(OUT/'branch-predictions.json',rows)
    print('branch',out['ensemble']['all'])
def main(task,*extra):
    pinned()
    with mutex('panel-read' if task in ('test','results') else 'campaign'):
        if task=='panel':panel(*map(int,extra))
        elif task=='results':results()
        elif task=='roots':harvest.batch('diagnostic',[(j,harvest.roots('diagnostic',j,64)) for j in (0,64)],8)
        elif task=='diagnostic':diagnostic()
        elif task=='test':
            import corpus
            from scoring import Reader
            reader=Reader('pilot')
            choices=forecast_branch('probe',load(branch.planname('probe',0)),reader)
            assess_branch('probe',choices)
            v=load(draw.path_of('probe',0))
            pred=forecast('probe',v,reader)
            groups=[measure(t,p,r,True) for (t,r,h),p in zip(corpus.plan_inputs('probe',0),pred['predictions'],strict=True)]
            stats=summarize(groups)
            assert set(stats)==set('ABC')
            print('panel code test',len(groups))
        else:raise ValueError(task)
if __name__=='__main__':run(main)
