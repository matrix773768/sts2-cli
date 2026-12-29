"""Treat D4 as a finite instrument. No conclusions about actual wins from these errors."""
from pairs8 import *
from itertools import chain
CATS=['partition','lethal','defence','life','growth','shuffle','heavy']
def layer(v):
    left,right=v['spectrum']
    a,b=[dict(v['evidence'])[j]for j in (0,1)]
    marks=v['window'][2]
    n=v['n'];assert n%20==0
    signal=np.zeros((n,7))
    for i,_,x in marks:signal[i]=x
    x=[[np.array([t[p]for t in z['traces']],dtype=float)for z in (*source,last)]for p in [0,4]for source,last in ((left,a),(right,b))]
    q=np.array(x[0])-np.array(x[1])
    steps=np.array(x[2])+np.array(x[3])
    assert (steps[1]>=steps[0]).all()and(steps[2]>=steps[1]).all()
    return q,steps,signal
def study(z,k):
    q,steps,signal=layer(z)
    nt=q.shape[1]//2;parts=nt//10
    hold=np.mean(q[2,nt:]);prob=np.mean(q[2,:nt])
    rng=np.random.default_rng(184038+k)
    resh=lambda a:a.reshape((parts,10))
    correction=resh(q[2,:nt]-q[0,:nt])
    base=resh(q[0,:nt])
    root=base.mean(1)
    increments=resh(steps[2,:nt]-steps[0,:nt])
    a0=resh(steps[0,:nt]).sum(1)
    ref=resh(q[2,:nt]).mean(1)
    offers=signal[:nt]
    value=offers.sum(1)
    def rank(v):
        return np.argsort(-resh(v),axis=1,kind='stable')
    idx=rank(value)
    # Same actual deeper values, compare allocation and statistical correction separately.
    strat=np.take_along_axis(idx,np.arange(0,10,2)[None,:]+rng.integers(2,size=(parts,5)),axis=1)
    high=np.argsort(rng.random((parts,4)),axis=1)[:,:3]
    low=4+np.argsort(rng.random((parts,6)),axis=1)[:,:2]
    choice=np.take_along_axis(idx,np.concatenate([high,low],axis=1),axis=1)
    stats=[];coverage=[]
    def compare(name,total,edges):
        stats.append(dict(algorithm=name,distortion=float(np.mean(total-ref)),mse_batch=float(np.square(total-ref).mean()),
            flip_batch=float(np.mean((total<0)!=(ref<0))),mse_fresh=float(np.square(total-hold).mean()),
            regret=float(np.mean(abs(hold)*((total<0)!=(hold<0)))),edges=float(edges.mean()),
            flip_fresh=float(np.mean((total<0)!=(hold<0)))))
    def score(name,indices,w=1.):
        p=np.take_along_axis(correction,indices,axis=1)
        effort=a0+np.take_along_axis(increments,indices,axis=1).sum(1)
        total=root+np.sum(p*w,axis=1)/10
        compare(name,total,effort)
    compare('D2',root,a0)
    compare('D3',resh(q[1,:nt]).mean(1),resh(steps[1,:nt]).sum(1))
    compare('D4',ref,resh(steps[2,:nt]).sum(1))
    score('R',np.broadcast_to(np.arange(5),(parts,5)))
    score('E',idx[:,:5])
    score('opposite',idx[:,5:])
    score('spread',strat)
    score('spread_full',strat,2.)
    score('tier',choice)
    score('tier_full',choice,np.array([[4/3]*3+[3.]*2]))
    # Is a mark associated with a meaningful correction to the PAIR, not either level?
    for j,col in enumerate(['priority',*CATS]):
        v=offers[:,j-1]if j else value
        r=rank(v)
        d=np.abs(correction)
        match=np.take_along_axis(d,r[:,:5],axis=1)
        share=resh(v)>0
        coverage.append(dict(event=col,on=int(share.sum()),n=nt,impact=float(d[share].sum()),rest=float(d[~share].sum()),
            total=float(d.sum()),selected=float(match.sum()),available=int((resh(v).max(1)>resh(v).min(1)).sum()),batches=parts))
    return stats,coverage
def summary(label,pub=None):
    base='spectrum/'+label
    cases=get(base+'/design.json')['targets']
    allstats=[];marks=[];n=Counter()
    for k,c in enumerate(cases):
        r=get(f'{base}/item{k:03}.gz')
        n['forced'if r.get('forced')else c['group']]+=1
        if r.get('forced'):continue
        a,b=study(r['result'],k)
        meta=dict(group=c['group'],donor=r['donor'],root=k,cell=c['cell'])
        allstats.extend(meta|q for q in a);marks.extend(meta|q for q in b)
    print(n)
    results=[];hits=[]
    groups=['all','ordinary','hard','disagreement','1Normal','2Normal']
    for scope in groups:
        chosen=lambda x:scope in ('all',x['group'],x['cell'])
        baseline={r['root']:r for r in allstats if chosen(r)and r['algorithm']=='D3'}
        if not baseline:continue
        for method in sorted(set(x['algorithm']for x in allstats)):
            y=[x for x in allstats if chosen(x)and x['algorithm']==method]
            delta=[(x['donor'],[x[k]-baseline[x['root']][k]for k in ('mse_fresh','regret')])for x in y]
            def m(k):return mean(v[k]for v in y)
            results.append(dict(group=scope,method=method,roots=len(y),
                error_batch=round(math.sqrt(m('mse_batch')),5),error_fresh=round(math.sqrt(m('mse_fresh')),5),flip_batch=round(m('flip_batch'),5),
                flip_fresh=round(m('flip_fresh'),5),loss_fresh=round(m('regret'),5),trial_edges=round(m('edges'),3),
                **flat(['delta_mse','delta_loss'],ci(delta,count=1999))))
            if scope=='all':print(method,results[-1]['error_batch'],results[-1]['error_fresh'],round(m('regret'),4),round(m('edges'),1))
        for event in ['priority',*CATS]:
            y=[x for x in marks if chosen(x)and x['event']==event]
            def s(k):return sum(v[k]for v in y)
            hits.append(dict(group=scope,signal=event,n=s('n'),on=s('on'),on_fraction=round(s('on')/s('n'),5),
                tested=round(s('available')/s('batches'),5),mean_abs_if_on=round(s('impact')/s('on'),5)if s('on')else'',
                mean_abs_if_off=round(s('rest')/(s('n')-s('on')),5)if s('n')>s('on')else'',
                captured=round(s('selected')/s('total'),5)if s('total')else''))
            if scope=='all':print(event,hits[-1]['on_fraction'],hits[-1]['captured'])
    if pub:
        publish(pub+'_DEPTH.csv',results);publish(pub+'_EVENTS.csv',hits)
        save(base+'/scores.gz',dict(stats=allstats,marks=marks))
if __name__=='__main__':summary(*sys.argv[1:])
