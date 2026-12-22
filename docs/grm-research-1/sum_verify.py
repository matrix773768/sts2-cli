"""Reconstruct every observed query and score offline. Only cold check calls the trained searcher."""
from integer_check import *
from sum_stats import GROUPS,a
def verify(final,cold):
    peak=0
    data=a.dataset(*a.SETTINGS)
    p=js('sum-lock.json')
    assert all(fh(k)==v for k,v in p['files'].items()) and a.meta(*data)==p['meta']
    truth_all(data)
    spec,pos,x,y,repeat=data
    b=len(y);batch=np.arange(b)[:,None]
    bank={};frozen=0;total=0;cost=0;ctrl={};m={};z0=0
    for s in a.SEEDS:
        for mode in GROUPS:
            t=a.TOP/(str(s)+'-'+mode)
            if not(t/'complete.json').exists():
                assert not final
                continue
            stamp=js(t/'identity.json');receipt=js(t/'complete.json')
            assert stamp['seed']==s and stamp['mode']==mode and stamp['source']==fh('sum-lock.json')
            assert stamp['weights']==fh(D/'inverse-fit'/'learn'/str(s)/'32768.pt')
            assert receipt['receipt']==fh(t/'receipt.npz')and receipt['hash']==fh(t/'scores.gz')
            summaries=unpack(t/'scores.gz')
            q=get_np(t/'receipt.npz')
            asked=q['queries'];ans=q['answers']
            assert asked.shape==(b,64,4)and 0<=asked.min()and asked.max()<a.POOL
            assert np.all(np.diff(np.sort(asked,2),axis=2)>0)
            assert np.array_equal(ans,np.stack([u[v].astype('int64').sum(-1)for u,v in zip(y,asked)]))
            for j in range(5):
                assert (asked[:,j,:]==np.delete(np.arange(5),j)).all()
            assert (asked[:,5:,:3]==np.arange(3)).all()
            # Invert the leave-one-out matrix by solving the linear system. Later subtract three anchors.
            a5=np.ones((5,5))-np.eye(5)
            inferred=np.rint(np.linalg.solve(a5,ans[:,:5].T).T).astype('int64')
            assert np.array_equal(inferred,y[:,:5])
            label=np.hstack((inferred,ans[:,5:]-inferred[:,:3].sum(1)[:,None]))
            ix=np.hstack([np.tile(np.arange(5),(b,1)),asked[:,5:,3]])
            assert np.all(np.diff(np.sort(ix,1),axis=1)>0)
            assert np.array_equal(y[batch,ix],label)
            cost+=ix.size
            if mode!='disagree':
                if mode in ctrl:assert np.array_equal(ctrl[mode],ix)
                ctrl[mode]=ix
            if mode=='passive':assert (ix==np.arange(64)).all()
            if mode=='mixed':
                rng=np.random.default_rng(950901)
                for i,n in zip(a.DOSE,a.DOSE[1:]):
                    r=rng.random((b,a.POOL));r[batch,ix[:,:i]]=-np.inf
                    assert np.array_equal(np.argsort(-r,1)[:,:n-i],ix[:,i:n])
            for row,n in zip(receipt['records'],a.DOSE,strict=True):
                f=t/f'{n}.npz'
                assert row['digest']==fh(f)
                j=get_np(f)
                eq(j,support=ix[:,:n],observed=label[:,:n],edge=(ix[:,:n]>=96).sum(1),nonzero=(label[:,:n]>0).sum(1))
                for key in ('warm','action'):
                    v,_=execute(j[key],x,True)
                    fit=(v[batch,ix[:,:n]]==label[:,:n]).all(1)
                    assert np.array_equal(fit,j['accepted'] if key=='warm'else j['exact']>0)
                    test=v[:,a.POOL:]==y[:,a.POOL:]
                    h=test.all(1)
                    eq(summaries[str(n)][key],both=h,flat=test[:,:64].all(1),broad=test[:,64:].all(1),count=test.sum(1))
                    if n==16 and key=='warm':bank[mode,s]=h.astype(int)
                    if n==5:
                        if s in m:assert np.array_equal(m[s],h)
                        m[s]=h
                    total+=b
                if n==16 and cold:
                    model=a.load('learn',s,32768,'cpu')
                    act,hits,choices,best,bag,priors=a.gather(model,x[batch,:,ix[:,:n]].transpose(0,2,1),label[:,:n].astype(np.int32))
                    eq(j,action=act,menu=bag,exact=hits.sum(1),valid=choices.sum(1))
                    frozen+=len(act)
                safety()
            z0+=1
            print(now(),mode,s,total,cost,flush=True)
    if final:
        groups=np.array(spec)[:,0]
        u=np.stack([bank['disagree',s]-bank['mixed',s]for s in a.SEEDS])
        overall=sum(u[:,groups==k].mean()*.25 for k in range(3,7))
        row=next(j for j in readtab('total-paired')if j['trial']=='disagree-warm'and j['base']=='mixed-warm'and int(j['n'])==16)
        assert abs(float(row['net'])-overall)<1.e-10
        assert int(row['gain'])==(u>0).sum()and int(row['loss'])==(u<0).sum()
        assert total==136800 and cost==875520 and z0==15
        if cold:print(put('total-verified.json',dict(source=fh('sum_verify.py'),decoder=fh('integer_check.py'),planned=fh('sum-lock.json'),obs=cost,responses=total,cold=frozen,truth=y.size,effect=overall)))
if __name__=='__main__':
    with job('total-verify-'+sys.argv[1]):verify(sys.argv[1]=='final','cold'in sys.argv)
