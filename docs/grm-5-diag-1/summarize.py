"""Core paired estimates and crossed probes. Run on one output folder at a time."""
from probe import *
def interval(delta):
    # Sample whole worlds inside each of 8 balanced strata. All seeds paired.
    x=delta.mean(0).reshape(-1,8).T
    rng=np.random.default_rng(500512)
    stats=[]
    for j in range(50):
        idx=rng.integers(x.shape[1],size=(100,8,x.shape[1]))
        stats.extend(x[np.arange(8)[None,:,None],idx].mean((1,2)))
    return np.quantile(stats,[.025,.975])
def paired(b,h):
    assert h.shape==b.shape and h.dtype==b.dtype==bool
    return dict(n=b.size,ref=int(b.sum()),ok=int(h.sum()),lost=int((b&~h).sum()),gained=int((~b&h).sum()),delta=float(h.mean()-b.mean()))
def summarize(out,arms):
    rows=[];tests=[]
    for arm in arms:
        for panel in ['old','new']:
            for i,stage in enumerate(STAGES):
                f=out/(arm+'_'+stage.replace('/','_')+'_'+panel+'.npz')
                with np.load(f) as z:
                    good=z['hit'].reshape(7,-1,4).all(2)
                    valid=(z['status']==0).reshape(7,-1,4).all(2)
                assert good.shape==(7,2048) and (valid|~good).all()
                if not i:base=good
                for part,sel in [('all',slice(None))]+([('first32',slice(32)),('rest',slice(32,None))] if panel=='old' else []):
                    b,h=base[:,sel],good[:,sel];d=h.astype(int)-b
                    lo,hi=interval(d) if i==1 and part=='all' else ('','')
                    rows.append(dict(arm=arm,panel=panel,subset=part,stage=stage,**paired(b,h),
                        lost_legal=int((b&~h&valid[:,sel]).sum()),dropping_seeds=int((d.sum(1)<0).sum()),low=lo,high=hi))
        for stage in STAGES:
            tag=arm+'_'+stage.replace('/','_')
            for mode in ['grid','pre','rev']:
                with np.load(out/(tag+'_'+mode+'.npz')) as z:
                    h=z['hit'].reshape(7,512,5,3,2)
                if mode=='grid':ref=h
                for j,g in enumerate([5,6,7,8,18]):
                    for ri,r in enumerate(['max','min','sum','both']):
                        for ti,t in enumerate(['regular','zero']):
                            def take(a):return a[:,:,j,ri,ti] if ri<3 else a[:,:,j,:2,ti].all(2)
                            tests.append(dict(arm=arm,stage=stage,mode=mode,goal=g,reduction=r,threshold=t,**paired(take(ref),take(h))))
    for name,data in [('paired',rows),('crossed',tests)]:
        with (out/(name+'.csv')).open('x',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,list(data[0]));w.writeheader();w.writerows(data)
if __name__=='__main__':summarize(Path(sys.argv[1]),sys.argv[2:] or ['DV','DH','CV','CH'])
