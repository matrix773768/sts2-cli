"""Primary paired panel summaries from disjoint physical tickets, after full proof."""
from measures12 import *
from functools import lru_cache
LABEL={'T':'TREE10','Extra2':'Extra','Extra12':'ExtraE'}
def asname(key):return LABEL.get(key,key)
def seconds(x):
    return x['control']['whole']*1e-9 if x.get('control') else x['result']['wall']
def entry(f):
    if f.get('control'):
        c=f['control']
        return c['settled'],c['tape']
    w=f['result']['world']
    return w['settled'][0]['hp'],w['tape']
class Panel:
    """Do not pool repeated donors from different cells as independent fights."""
    def __init__(self,manifest,fixed=False):
        n=10000
        self.keys=list(manifest);self.fixed=fixed
        ds,cells=zip(*manifest.values())
        self.cells=sorted(set(cells));self.ds=sorted(set(ds))
        D=len(self.ds)
        self.ix=np.array([self.ds.index(d) for d in ds])
        self.codes=np.array([self.cells.index(c) for c in cells])
        size=len(ds);k=len(self.cells)
        assert k==4
        resamp=np.random.default_rng(12021).integers(D,size=(n,D))
        self.indices=resamp
        weights=np.zeros((n+1,size))
        count=np.vstack((np.ones(D),np.stack([np.bincount(r,minlength=D)for r in resamp])))
        self.loo=np.ones((D,size))
        if fixed:
            weights=count[:,self.ix]
            self.loo=(self.ix[None,:]!=np.arange(D)[:,None]).astype(float)
        else:
            for j in range(k):
                at=np.flatnonzero(self.codes==j)
                donors=self.ix[at]
                unit=np.bincount(donors,minlength=D)[donors]
                v=count[:,donors]/unit
                ok=v.sum(1)>0
                weights[~ok]=np.nan
                weights[:,at]=v/np.maximum(v.sum(1,keepdims=True),1)
                v=(donors[None,:]!=np.arange(D)[:,None])/unit
                self.loo[:,at]=v/v.sum(1,keepdims=True)
        self.valid=np.isfinite(weights).all(1)
        self.weights=weights[self.valid]/weights[self.valid].sum(1,keepdims=True)
        self.loo/=self.loo.sum(1,keepdims=True)
        self.empty=int((~self.valid).sum())
    def view(self,vals):
        v=np.array(vals,dtype=float)
        samples=self.weights@v
        return [float(samples[0]),*pct(samples[1:])]
    def comparison(self,x,y):
        a=np.array(x);b=np.array(y)
        d=a-b
        both=(a>0)&(b>0)
        gain=(a>0)&(b==0);loss=(b>0)&(a==0);ok=d!=0
        loo=self.loo@d
        one=self.weights[0]
        return dict(delta=self.view(d),wins=self.view(gain.astype(float)-loss),rescue=int(gain.sum()),lost=int(loss.sum()),same=int(both.sum()),
            lived=float(one[both]@d[both]/one[both].sum())if both.any()else None,worst=[self.keys[int(np.argmin(d))],float(min(d))],
            best=[self.keys[int(np.argmax(d))],float(max(d))],loo=[float(min(loo)),float(max(loo))],
            cells={c:float(one[mask]@d[mask]/one[mask].sum())for j,c in enumerate(self.cells)if (mask:=self.codes==j).any()},
            severe=int(sum(d<=-5)),changed=int(sum(ok)),conditional=float(np.mean(d[ok]))if ok.any()else None)
    def archive(self,label):
        save(W/f'stat/{label}_draws.gz',dict(donors=self.ds,indices=self.indices,valid=self.valid,empty=self.empty,keys=self.keys))
def rows_for(name):
    a,b=('fw','bw') if name=='hard'else ('sf','sb')
    plan=read(W/'confirmed.json')
    raw=defaultdict(dict);startup=[];out=[];material=Counter()
    for part in ('0','1'):
        f=a+part;rev=b+part
        refs=[read(W/f'matches/{tag}/order.json') for tag in (f,rev)]
        assert [x[1:3]for x in refs[0]['order']]==[x[1:3]for x in reversed(refs[1]['order'])]
        for tag,t in zip([f,rev],refs):
            assert t['arms']==plan['arms'][name]
            startup.append([tag,t['total']/1e9,t['ready']/1e9,t['online']/1e9,t['headers']])
        for r,_ in read(W/f'panels/{name}{part}.gz'):
            u=r['id'];p=read(W/f'cold/{f}/{u}.gz')
            cold={v['method']:v for v in p['rows']}
            assert len(cold)==len(plan['arms'][name])
            original=None
            for method in plan['arms'][name]:
                m=asname(method)
                left,right=(read(W/t/method/(u+'.gz')) for t in (f,rev))
                val,seq=entry(left);cc=cold[method]
                assert (val,seq)==entry(right) and val==cc['hp'] and len(seq)==cc['moves']
                if method=='P':original=(val,seq)
                if method=='Compat':assert original==(val,seq),('P mismatch',u)
                l,rtime=seconds(left),seconds(right)
                row=dict(id=u,donor=r['donor'],cell=r['cell'],method=m,hp=val,win=int(val>0),
                    seconds=(l+rtime)/2,reverse_ok=1,cold_ok=1,forward=l,reverse=rtime,potions=cc['potions'],paid=cc['paid'],moves=len(seq),proof=cc['digest'])
                out.append(row)
                def lanes(x):
                    h=x.get('result',{});m=h.get('models11',{})
                    return {k:sum(float(z.get(k,0)) for z in m.values()) for k in ('unique','queries','forward_ns','quote_ns','evidence_ns','terminal','planning','simulation','joint','strict','missing','e_cache')}
                counts=lanes(left);other=lanes(right)
                for key in counts:
                    if key.endswith('_ns'):counts[key]=(counts[key]+other[key])*.5
                    else:assert counts[key]==other[key]
                info=left.get('result',{}).get('f11',{})
                # Keep physical settlement and visits on the same denominator.
                raw[m][u]=dict(**row,sizes=counts,usage=info,calls=cc['counts'],tape=sig(seq))
    return out,raw,startup
def panel(name):
    conf=read(W/'confirmed.json');pn=Panel(conf[name]);pn.archive(name)
    out,by,startup=rows_for(name);ks=pn.keys
    def arr(k,field='hp'):return np.array([by[k][u][field]for u in ks])
    cost=arr('P','seconds')
    perf={};comparisons={}
    for k,g in by.items():
        assert set(g)==set(ks)
        v=arr(k);t=arr(k,'seconds');rho=t/cost
        counts=Counter();visits=Counter();ctrl=Counter()
        for x in g.values():counts.update(x['sizes']);visits.update(x['usage']);ctrl.update(x['calls'])
        perf[k]=dict(hp=pn.view(v),win=pn.view(v>0),victories=int(sum(v>0)),n=len(v),potions=int(arr(k,'potions').sum()),paid=int(arr(k,'paid').sum()),
            times=stats(t),relative=stats(rho),total=float(t.sum()),ratio=float(t.sum()/cost.sum()),peak=ks[int(np.argmax(rho))],
            clocks=[float(arr(k,f).sum())for f in ['forward','reverse']],limit=[s for s,r in zip(ks,rho)if r>20],
            cost=counts,calls=ctrl,visits=visits,used=sum(x['sizes']['unique']>0 for x in g.values()))
        for ref in by:
            if k!=ref:comparisons[k+'-'+ref]=pn.comparison(v,arr(ref))
        print(name,k,round(perf[k]['hp'][0],4),perf[k]['victories'],round(perf[k]['ratio'],3),flush=True)
    save(W/f'stat/{name}.gz',dict(by=by,perf=perf,comp=comparisons,ready=startup,empty=pn.empty))
    table(name,out)
    if name=='hard':
        cross=defaultdict(dict)
        for u in ks:
            z=read(W/f'cold/cross/{u}.gz')
            for v in z['rows']:
                c=v['method'];obs=read(W/f'cross/{c}/{u}.gz')
                assert entry(obs)[0]==v['hp']
                cross[c][u]=dict(hp=v['hp'],calls=obs['arms'],seconds=seconds(obs))
        by.update(cross)
        a,b,c,d=map(arr,['Plan','BN','NB','B12'])
        first=(c-a+d-b)/2;later=(b-a+d-c)/2
        assert np.array_equal(first+later,d-a)
        assert abs(pn.view(first)[0]+pn.view(later)[0]-pn.view(d-a)[0])<1.e-9
        table('swap',[dict(id=u,y00=a[i],y01=b[i],y10=c[i],y11=d[i],first=first[i],later=later[i])for i,u in enumerate(ks)])
        save(W/'stat/cross.gz',dict(cross=cross,first=pn.view(first),later=pn.view(later),total=pn.view(d-a),delta={m:pn.comparison(arr(m),a)for m in ('NB','BN')}))
if __name__=='__main__':
    for g in sys.argv[1:]:panel(g)
