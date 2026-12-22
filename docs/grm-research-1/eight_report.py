"""Answer scoring after prescriptions, responses and all compatible pairs are fixed."""
from eight_design import *
from eight_send import predictions
SCHEMES=['limited','sample','cross','priority','sample_priority','cross_priority','whole']
CONTRAST=[(0,1),(0,2),(0,6),(3,6),(3,4),(3,5)]
def topics(layout):
    indices,types=layout[1:]
    return np.array([sum(t in types[w]for t in (a,b))for w,a,b,ordr in indices])
def score():
    cfg=check()
    p=T/'sent.json'
    item=js(p)
    assert item['frozen']==fh('eight-lock.json') and item['sets']==fh(T/'pairs.json')and item['solvers']==fh(T/'learned.json')
    assert fh('tables/eight-library.csv')==item['ledger']
    assert fh(T/'query.npz')==cfg['truth'] and fh(T/'sealed.gz')==cfg['layout']
    frames=unpack(T/'sealed.gz')
    eligible=topics(frames);d=get_np(T/'query.npz')
    worlds=get_np(T/'groups.npz')['context']
    receipts=item['choices']
    bundles=[];costs=[];keys=list(receipts)
    for seed,signed in receipts.items():
        choices=T/f'picks-{seed}.npz'
        assert fh(choices)==signed
        r=get_np(choices)
        bundles.append(np.stack([r['m'+str(m)]for m in LESSONS]))
        costs.append(dict(seed=seed,seconds=js(T/(seed+'.json'))['seconds'],lesson_problems=1536,bindings=812,partitions=35))
    proposals=np.stack(bundles)
    # memory use, threshold, solver are held fixed at query time
    got=proposals!=-1
    hit=np.zeros_like(got)
    distinct=0
    for i,(x,y)in enumerate(zip(d['x'],d['y'])):
        a=proposals[:,:,i]
        codes,ix=np.unique(a,return_inverse=True)
        r=predictions(x,codes.clip(min=0))
        v=(codes>=0)&(r==y).all(1)
        hit[:,:,i]=v[ix].reshape(a.shape)
        distinct+=int((codes>=0).sum())
    assert got[:,:,:,:,3:].all() and not got[:,0,:,:,:3].any()
    assert np.array_equal(hit[:,:, :, :,6],np.broadcast_to(hit[0,0,:,:,6],hit[:,:,:,:,6].shape))
    strata=[];records=[];paired=[];ex=[];group=[]
    for label in [2,1,0]:
        ids=np.stack([np.flatnonzero((worlds==k)&(eligible==label))for k in range(24)])
        for j,m in enumerate(LESSONS):
            for k,n in enumerate(DOSES):
                hdr=dict(in_context=label,practice=m,support=n)
                truth=hit[:,j,ids,k,:];ret=got[:,j,ids,k,:]
                assert truth.shape==(len(keys),24,ids.shape[1],7)
                for a,name in enumerate(SCHEMES):
                    alltrue=truth[:,:,:,a]
                    records.append(dict(**hdr,method=name,n=alltrue.size,submitted=ret[:,:,:,a].sum(),correct=alltrue.sum()))
                    for r,w in enumerate(keys):
                        strata.append(dict(**hdr,seed=w,method=name,n=alltrue[r].size,correct=alltrue[r].sum(),returned=ret[r,:,:,a].sum()))
                for u,v in CONTRAST:
                    a=truth[:,:,:,u];b=truth[:,:,:,v]
                    changes=a.astype(int)-b
                    diff=changes.mean((0,2))
                    rng=np.random.default_rng(519072)
                    l,h=np.quantile(rng.choice(diff,(5000,24)).mean(1),[.025,.975])
                    out=(diff.sum()-diff)/23
                    base=dict(**hdr,first=SCHEMES[u],second=SCHEMES[v])
                    paired.append(dict(**base,n=a.size,gain=(a&~b).sum(),lost=(b&~a).sum(),net=diff.mean(),lo=l,hi=h,positive=(changes.sum((1,2))>0).sum(),drop_lo=out.min(),drop_hi=out.max()))
                    group.extend(dict(**base,environment=world,first_ok=int(a[:,world].sum()),second_ok=int(b[:,world].sum()),n=a[:,world].size,improve=dlt)for world,dlt in enumerate(diff))
                    if j==2 and k in (0,1)and (u,v)in ((0,1),(3,6)):
                        for sign in (-1,1):
                            found=np.argwhere(changes==sign)
                            if len(found):
                                si,g,bx=map(int,found[0])
                                i=int(ids[g,bx])
                                ex.append(dict(**base,row=i,seed=keys[si],gain=sign,environment=g,first_action=proposals[si,j,i,k,u],second_action=proposals[si,j,i,k,v],task=frames[1][i]))
    compatible=[]
    for start,h in js(T/'pairs.json').items():
        a=T/('join-'+start+'.gz')
        assert fh(a)==h
        r=unpack(a);v=r['sets']
        compatible.append(dict(start=start,seconds=r['seconds'],checked=sum(n for a,n in v),**{f'count_{n}':sum(len(a[i])for a,u in v)for i,n in enumerate(DOSES)}))
    hashes={k:table('eight-'+k,v)for k,v in [('results',records),('seeds',strata),('paired',paired),('contexts',group),('join',compatible),('network',costs)]}
    print(put('eight-results.json',dict(source=fh('eight_report.py'),committed=fh(p),metrics=hashes,witness=ex,actions=hit.size,unique=distinct)))
if __name__=='__main__':
    with job('eight-score'):score()
