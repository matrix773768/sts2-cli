"""Describe precommitted contrasts without attaching unmatched counterfactual outcomes."""
from study_f10 import *
def analyse():
    meta,mat=load('fixed');ys=measurements('fixed')
    top={(r['root'],r['arm'],int(r['seed'])):int(r['candidate']) for r in rows(D/'picks.csv')}
    scores=get(W/'choices.gz')
    models={v['seed']:Model(v['key'],v)for v in get(H/'models1024.json')if v['arm']=='N2'}
    detail=[];depend=[];exposure=[];erased=defaultdict(list)
    pay=defaultdict(list)
    for k,a,u,h,t,y,sig0 in get(W/'rechecked/fixed.gz'):pay[k,a].append((h,t,y))
    for r,x in zip(meta,mat):
        k=r['root'];y=ys[k];obs=read(r)
        traces=obs['flows'];ct=sum('series'in z for row in traces for z in row)
        for a,hp in y.items():
            yy=[v for v in get(W/'labels/fixed'/(k+'.gz'))['records']if v['a']==a]
            terms=[x[a]for x in traces]
            good=all(t['score']!=None for t in terms)
            projected=avg(t['score']for t in terms)if good else ''
            f=pay[k,a];assert len(f)==16
            detail.append(dict(root=k,donor=r['donor'],cell=r['cell'],turn=r['turn'],a=a,hp=avg(hp),wins=int((hp>0).sum()),
                pCost=avg(t[0]for t in f),future=avg(t[1]for t in f),drinks=avg(t['drinks']for t in yy),
                steps=avg(t['steps']for t in yy),turns=avg(t['turns']for t in yy),projected=projected,
                support=sum(t['score']!=None for t in terms),trace=sum('series'in t for t in terms),
                pressure=avg(t.get('series',[0])[0]for t in terms)if good else '',
                tail=avg(t.get('series',[0]*5)[4]for t in terms)if good else '',
                actual=obs['public']['board']['hp'],reveal=int(obs['known'][a]==None),
                enemies='/'.join(t['kind'].split('"')[1]for t in obs['public']['board']['enemies']if t['hp']>0)))
        for seed,m in models.items():
            p=top[k,'N2',seed];a=top[k,'N1',seed];q=top[k,'NQ',seed];b=r['methods']['Plan']
            v=m(x);assert np.array_equal(v,scores[k][f'N2{seed}'])
            def delta(v):return round(float(v[p]-v[a]),5)
            changes={}
            for mode in ('mask','clear','reverse','swap','supply','demand','target'):
                predict=m(perturb(x,mode));j=choose(r['words'],predict)
                changes[mode]=delta(predict);changes[mode+'Choice']=j
                erased[mode,r['support']].append(dict(changed=int(j!=p),matched=int(j in y),effect=gap(y,p,j)if j in y else None))
            if p!=a:
                depend.append(dict(root=k,seed=seed,support=r['support'],n2=p,n1=a,nq=q,plan=b,
                    delta=gap(y,p,a),se=round(np.std(y[p]-y[a],ddof=1)/4,4),traces=ct,live=delta(v),
                    n1gap=delta(scores[k][f'N1{seed}']),**changes))
            exposure.append(dict(root=k,seed=seed,traces=ct,full=int(r['support']=='full'),methods=len(y),
                spread=float(max(map(np.mean,y.values()))-min(map(np.mean,y.values()))),
                d21=gap(y,p,a),d2p=gap(y,p,b),pick=p,plan=b,
                flip=int(p!=a),width=r['n'],legacy=int(p==r['methods']['Direct']),old=int(p==b),q=int(p==q),
                inherited=int(r['methods']['Direct']==b),unavailable=int(not all(col[p]['score']!=None for col in traces))))
    table('DETAIL',detail);table('DECISIONS',depend);table('EXPOSURE',exposure)
    table('DISRUPT',[dict(mode=m,support=s,n=len(g),flips=sum(t['changed']for t in g),paired=sum(t['matched']for t in g),
        matchedDelta=avg(t['effect']for t in g if t['matched']))for (m,s),g in erased.items()])
    print('changes',len(depend),'trace zero',sum(t['traces']==0 for t in depend))
if __name__=='__main__':analyse()
