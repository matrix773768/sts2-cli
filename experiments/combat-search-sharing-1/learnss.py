"""Exploration-only fit, then locked inference on other worlds. No game-policy training."""
from envss import *
import numpy as np
from basis import design
from tickets import redact,remote
from predictss import geometry
def fit():
    entries=get('sample.json')
    dev={entries['keys'][k]['donor']for k in entries['roles']['explore']}
    assert len(dev)==64
    A=[];y=[];w=[];count=0;observed=set()
    for f in sorted((OUT/'grid/e48').glob('*.gz')):
        cell=read(f);p=cell['r']
        assert p['donor']in dev and p['group']=='explore'
        arms=cell['data']['arms']
        if len(arms)!=2:continue
        observed.add(p['donor'])
        dx=[];dy=[]
        for arm in arms:
            view=redact(arm)
            weight,_=geometry(view)
            mu=0.;target=0.
            for v,q,x in zip(view,weight,arm['rows']):
                b=x[-1]
                if b['end']:continue
                row=design(v)
                r=b['deep']-b['base']
                A.append(row);y.append(r);w.append(q)
                count+=1
                mu=mu+q*row;target+=q*r
            if isinstance(mu,np.ndarray):
                A.append(mu);y.append(target);w.append(.5)
            dx.append(mu);dy.append(target)
        if isinstance(dx[0]-dx[1],np.ndarray):
            A.append(dx[0]-dx[1]);y.append(dy[0]-dy[1]);w.append(1.)
    A=np.array(A);y=np.array(y);w=np.array(w)
    # Four smooth Huber updates to reduce the leverage of discontinuous deaths.
    eff=w.copy()
    for it in range(5):
        mat=(eff[:,None]*A).T
        coef=np.linalg.solve(mat@A+np.eye(A.shape[1])*1.5,mat@y)
        residual=y-A@coef
        eff=w/np.sqrt(1.+(residual/14.)**2)
        print(it,np.average(abs(residual),weights=w))
    info(len(observed),count,len(coef),save('fit/weights.json',dict(coef=coef.tolist(),donors=sorted(observed),
       train=digest(OUT/'guess/e48/commit.json'),source=digest(__file__),basis=digest(HOME/'basis.py'))))
def predict(series,name):
    params=get('fit/weights.json')
    assert params['basis']==digest(HOME/'basis.py')
    out=OUT/'prediction'/name;book={}
    with remote('residss.py')as ask:
        assert ask(params['coef'])==len(params['coef'])
        for f in sorted((OUT/'grid'/series).glob('*.gz')):
            x=read(f)
            assert x['r']['donor'] not in params['donors']
            if x['group']=='held':assert (OUT/'freeze.json').exists()
            arms=x['data']['arms']
            if len(arms)!=2:continue
            views=[redact(a)for a in arms];pred=[]
            for k in [1,2,3,4,8]:
                ids=ask(dict(k=k,views=views))
                vals=[]
                for v,a in zip(ids,arms,strict=True):
                    assert len(set(v))==len(v)<=k and all(0<=i<len(a['rows'])for i in v)
                    cells=[a['rows'][i][-1]for i in v]
                    assert not any(t['end']for t in cells)
                    vals.append([t['deep']-t['base'] for t in cells])
                result=ask(vals)
                pred.append([k,ids,vals,result])
            write(out/f.name,orjson.dumps(dict(hash=digest(f),pred=pred)))
            book[f.stem]=digest(out/f.name)
    info(len(book),save(f'prediction/{name}/commit.json',dict(at=now(),files=book,series=series,
        worker=digest(HOME/'residss.py'),weights=digest(OUT/'fit/weights.json'),broker=digest(__file__))))
def score(name):
    from revealss import decode
    from statistics import mean
    folder=OUT/'prediction'/name;lock=read(folder/'commit.json')
    rows=[]
    for key,h in lock['files'].items():
        path=folder/(key+'.gz')
        assert digest(path)==h
        item=read(path)
        f=OUT/'grid'/lock['series']/(key+'.gz')
        assert digest(f)==item['hash']
        x=read(f);r=x['r']
        obs=[decode(a)for a in x['data']['arms']]
        exact=all(a['full']for a in x['data']['arms'])
        for k,ids,vals,out in item['pred']:
            for m in out[0]:
                truth=0.;est=0.;loss=0.;hidden=0.;better=0.;worse=0.;count=0;hits=0
                for j in (0,1):
                    for i,((w,p,b),delta) in enumerate(zip(obs[j],out[j][m],strict=True)):
                        yy=b['deep']-b['base']
                        if i in ids[j]:
                            assert delta==yy
                            hits+=1
                        elif not b['end']:
                            loss+=w*abs(yy-delta)
                            hidden+=w
                            better+=w*(abs(yy-delta)+1e-8<abs(yy))
                            worse+=w*(abs(yy-delta)>abs(yy)+1e-8)
                            count+=int(abs(yy-delta)+1e-8<abs(yy))
                        truth+=(1-2*j)*w*(b['deep']+b['via'])
                        est+=(1-2*j)*w*(b['base']+b['via']+delta)
                regret=max(0.,-truth if est>1e-8 else truth)
                rows.append(dict(key=key,donor=r['donor'],cell=r['cell'],full=int(exact),method=m,k=k,
                    regret=regret,miss=int(regret>1e-8),mae=loss/2,abs=abs(est-truth),better=better/2,worse=worse/2,
                    hidden=hidden/2,count=count,probes=hits))
    save(f'score/{name}-model.gz',orjson.dumps(dict(lock=digest(folder/'commit.json'),rows=rows)))
    for m in out[0]:
        trial=[v for v in rows if v['method']==m and v['k']==4]
        print(m,len(trial),[round(mean(v[t]for v in trial),4)for t in ('mae','abs','regret','miss','better','worse')])
if __name__=='__main__':
    if sys.argv[1]=='fit':fit()
    if sys.argv[1]=='predict':predict(*sys.argv[2:])
    if sys.argv[1]=='score':score(*sys.argv[2:])
