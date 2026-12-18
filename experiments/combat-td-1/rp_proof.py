"""Read-only arithmetic reconstruction of the transfer panel, using family multiplicities."""
from dataset import *
from rp_review import csvrows
from hashlib import sha256

def recompute():
    v=Dataset()
    info=read(RES/'fresh-dev.json')
    plan=read(open_pin(info['plan']))
    assert plan['catalog']==pin(v.path) and plan['code']==sha(HERE/'rp_cases.py')
    with np.load(open_pin(info['predictions'])) as a:
        ids=a['ids'];estimate=a['yhat']
    assert sha256(ids.astype('<i8').tobytes()).hexdigest()==plan['rows']
    fights=np.flatnonzero((v.fights['source']==v.number('source','fresh'))&
                          (v.fights['split']==v.number('split','dev'))&(v.fights['n']>0))
    hard=[j for j in fights if v.label('room',v.fights[j]['room']) in TIERS]
    assert len(hard)==info['fights'] and np.array_equal(ids,np.concatenate([v.chain(i) for i in hard]))
    records=csvrows('fresh-dev.csv')
    arms=['P0','P1-MC','P1-TD']
    sums=defaultdict(lambda:np.zeros((2,4)))
    offset=0;errors=defaultdict(list);deaths=defaultdict(list)
    for j in hard:
        x=v.fights[j];s=int(x['seed']);r=v.label('room',x['room'])
        y=int(x['y']);n=int(x['n'])
        mask=estimate[offset:offset+n]-y
        sums[s][TIERS.index(r)]+=np.r_[n,(mask*mask).sum(0)]
        for part,indices in [('every',mask),('first',mask[:1]),('last',mask[-1:]),('not-last',mask[:-1])]:
            errors[part,r].extend(indices)
            if not y:deaths[part,r].extend(indices)
        offset+=n
    assert offset==info['C'] and len(sums)==info['families']
    for t in records:
        k=t['phase'],t['room'];i=arms.index(t['model'])
        d=np.asarray(errors[k])[:,i];m=np.asarray(deaths[k])[:,i]
        assert len(d)==int(t['C']) and np.allclose(
            [float(t[z]) for z in ('RMSE','MAE','bias','death_pred')],
            [np.linalg.norm(d)/np.sqrt(len(d)),abs(d).mean(),d.mean(),m.mean()],atol=1.e-10,rtol=0)
    terms=np.array([sums[s].ravel() for s in sorted(sums)])
    def result(a):return np.sqrt(.5*(a[:,1:4]/a[:,:1]+a[:,5:8]/a[:,4:5]))
    rms=result(terms.sum(0,keepdims=True))[0]
    rng=np.random.default_rng(plan['bootstrap'][0]);curves=[]
    for _ in range(plan['bootstrap'][1]//100):
        ids=rng.integers(len(sums),size=(100,len(sums)))
        w=np.array([np.bincount(row,minlength=len(sums)) for row in ids],dtype='f8')
        curves.append(result(w@terms))
    estimates=np.concatenate(curves)
    for r in csvrows('fresh-dev-paired.csv'):
        i=arms.index(r['before']);j=arms.index(r['after'])
        lo,hi=np.quantile(estimates[:,j]-estimates[:,i],[.025,.975])
        assert np.allclose([float(r[k]) for k in ('before_rmse','after_rmse','change','lo','hi')],
                    [rms[i],rms[j],rms[j]-rms[i],lo,hi],rtol=0,atol=1.e-10)
    print(len(sums),len(hard),offset,rms,'verified',flush=True)

if __name__=='__main__':recompute()
