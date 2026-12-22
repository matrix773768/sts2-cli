"""Study of overlapping observations. Analyze immutable receipts only."""
from lab import *
import sum_acquire as a
GROUPS=('passive','mixed','disagree')
def inspect(ids,final):
    data=a.dataset(*a.SETTINGS)
    assert a.meta(*data)==js('sum-lock.json')['meta']
    cases=data[0]
    where=[np.where(np.array(cases)[:,0]==k)[0].reshape(-1,12)for k in range(3,7)]
    assert list(map(len,where))==[3,9,32,32]
    out={};detailed=[];by=[];resources=[];trajectory=[]
    for s in ids:
        for group in GROUPS:
            dest=a.TOP/f'{s}-{group}'
            if not(dest/'complete.json').is_file():
                assert not final
                continue
            state=js(dest/'complete.json')
            assert fh(dest/'scores.gz')==state['hash']
            scores=unpack(dest/'scores.gz')
            assert len(state['records'])==len(a.DOSE)
            for t,n in zip(state['records'],a.DOSE):
                f=dest/f'{n}.npz'
                assert t['digest']==fh(f)
                info=get_np(f)
                prefix=dict(seed=s,policy=group,dose=n)
                resources.append(dict(**prefix,root=len(cases),exposures=(n-(0 if n==5 else 5 if n==8 else n//2))*len(cases),search=t['search'],time=t['seconds'],observed_nonzero=info['nonzero'].sum(),sampled_boundary=info['edge'].sum(),expanded=info['valid'].sum(),menu=info['menu'].shape[1]))
                for dec in ('action','warm'):
                    key=(group,dec,n)
                    result={j:np.asarray(v)for j,v in scores[str(n)][dec].items()}
                    hit=result['both']
                    out.setdefault(key,{})[s]=hit
                    source=info['exact']>0 if dec=='action'else info['accepted']
                    for k,w in enumerate(where,3):
                        v=w.reshape(-1)
                        row=dict(**prefix,answer=dec,length=k)
                        by.append(dict(**row,total=len(v),hit=hit[v].sum(),normal=result['flat'][v].sum(),wide=result['broad'][v].sum(),correct=result['count'][v].sum(),fit=source[v].sum(),hold=(info['selection'][v]!=0).sum()if dec=='warm'else 0,boundary=info['edge'][v].sum(),positive=info['nonzero'][v].sum()))
                        if n==16:
                            detailed.extend(dict(**row,form=cases[u[0]][1],total=len(u),hit=hit[u].sum(),fit=source[u].sum())for u in w)
            for dec in ('action','warm'):
                v=[out[group,dec,n][s]for n in a.DOSE]
                for i,j in ([(i,i+1)for i in range(4)]+[(0,4),(2,4)]):
                    for k,w in enumerate(where,3):
                        first=v[i][w];last=v[j][w]
                        stable=np.stack(v[i:j+1])[:,w].all(0)
                        trajectory.append(dict(policy=group,seed=s,answer=dec,k=k,start=a.DOSE[i],end=a.DOSE[j],size=first.size,first=first.sum(),last=last.sum(),remain=(first&last).sum(),always=stable.sum(),recovered=(first&last&~stable).sum(),lost=(first&~last).sum(),gained=(~first&last).sum(),both_wrong=(~first&~last).sum()))
    combos=[]
    def center(x):
        return np.mean([x[...,ind].mean((-1,-2)) for ind in where],0)
    for key,v in out.items():
        values=np.stack(list(v.values()))
        for s,h in v.items():combos.append(dict(policy=key[0],answer=key[1],n=key[2],seed=s,ok=h.sum(),total=len(h),macro=center(h)))
        if key[1]=='warm':print(key[0],key[2],len(v),values.sum(1).tolist(),round(center(values).mean(),5))
    if not final:return
    table('total-cost',resources);table('total-structure',detailed);table('total-layer',by);table('total-seed',combos);table('total-path',trajectory)
    paired=[];omit=[]
    for n in a.DOSE:
        for p0,p1 in [(('disagree','warm'),('mixed','warm')),(('disagree','warm'),('passive','warm')),(('mixed','warm'),('passive','warm')),(('disagree','warm'),('disagree','action')),(('mixed','warm'),('mixed','action'))]:
            def stack(c):return np.stack([out[c+(n,)][s]for s in ids]).astype(int)
            v=stack(p0)-stack(p1);seeded=center(v)
            z=v.mean(0)
            rng=np.random.default_rng(135244)
            bs=np.zeros(5000);bt=bs.copy();lows=[]
            pref=dict(n=n,trial='-'.join(p0),base='-'.join(p1))
            for k,w in enumerate(where,3):
                l=len(w);u=z[w]
                bs+=u.mean(1)[rng.integers(l,size=(5000,l))].mean(1)/4
                bt+=u[np.arange(l)[None,:,None],rng.integers(12,size=(5000,l,12))].mean((1,2))/4
                for i in range(l):
                    delta=center(z)+(np.delete(u,i,axis=0).mean()-u.mean())/4
                    lows.append(delta)
                    if n==16:omit.append(dict(**pref,k=k,form=cases[w[i,0]][1],omitted=delta))
            paired.append(dict(**pref,count=v.size,gain=int((v>0).sum()),loss=int((v<0).sum()),net=center(z),positive=int(sum(seeded>0)),minimum=min(seeded),maximum=max(seeded),world_low=np.percentile(bt,2.5),world_high=np.percentile(bt,97.5),class_low=np.percentile(bs,2.5),class_high=np.percentile(bs,97.5),drop_min=min(lows),drop_max=max(lows)))
    table('total-paired',paired);table('total-exclude',omit)
if __name__=='__main__':
    with job('total-analysis-'+sys.argv[1]):inspect(a.SEEDS,sys.argv[1]=='final')
