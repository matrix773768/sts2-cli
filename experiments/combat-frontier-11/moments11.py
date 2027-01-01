"""Repeated identical first C, conditional on reaching it. No pooled candidate-variance proxy."""
from fit11 import Data
from correct11 import *
from measure11 import *
from data11 import answers
import torch
def summary(values,keys):
    a,b,c,*_=balanced([(r['donor'],'all',[r[k]for k in keys])for r in values],['all'])
    return [dict(metric=k,n=len(values),donors=len(set(r['donor']for r in values)),mean=t,lo=l,hi=v) for k,t,l,v in zip(keys,a,b,c)]
def strata(b):return int(b['hp']<40)
def constant():
    # Match only Plan, one state/action per repeated C in the training group.
    train=defaultdict(list);stats=Counter()
    for p in sorted((W/'native/Vtrain/train').glob('*.gz')):
        a=read(p);seen=defaultdict(list)
        for r in a['rows']:
            if not r['cuts']:continue
            b=r['cuts'][0]['c'];seen[(sig(b),strata(b))].append(r['end'])
        for (k,s),v in seen.items():
            if len(v)>1:train[s].append(st.variance(v))
    assert set(train)=={0,1}
    return {s:(st.fmean(t),len(t)) for s,t in train.items()}
def records_v():
    for f in sorted((W/'checks/Plan16').glob('*.gz')):
        z=read(f);p=z['info'];sub=defaultdict(dict)
        for r in z['rows']:
            if r['c']is None:continue
            b=r['c']['c'];key=(r['a'],sig(b))
            assert r['key'] not in sub[key];sub[key][r['key']]=r
        for (a,k),v in sub.items():
            rows=[v[t]for t in sorted(v)];r=rows[0]
            if len(rows)>=2:
                yield p,a,r['c']['c'],rows
@torch.inference_mode()
def run():
    import source11
    torch.set_num_threads(1)
    m=load(read(H/'models/main_KB_110.json'));weights=read(H/'evidence.json');prior=constant()
    raw=[];scores=[];diagnosis=[];aux=[];vals=list(records_v());t=time.monotonic()
    for r in range(0,len(vals),64):
        part=vals[r:r+64]
        bs=[v[2]for v in part]
        mu,var,proc,_,f,*_=online(m,*pack(bs))
        for i,(p,a,b,rows)in enumerate(part):
            key=sig([p['root'],a,b])[:24];ma=float(mu[i,0])*80;va=float(var[i,0])*6400
            ident=dict(state=key,donor=p['donor'],cell=p['cell'])
            for u in rows:raw.append(dict(**ident,world=u['key'],mu=ma,var=va,hp=u['hp'],win=u['win']))
            ys=[v['hp']for v in rows];n=len(rows);y=st.fmean(ys);s2=st.variance(ys)
            ref,k=prior[strata(b)]
            scores.append(dict(**ident,root=p['root'],index=a,n=n,hp=b['hp'],observed=y,mu=ma,var=va,observedVar=s2,
                train=ref,trainN=k,meanAbs=abs(ma-y),debias=(ma-y)**2-s2/n,vScore=(va-s2)**2,
                priorScore=(ref-s2)**2,vGain=(ref-s2)**2-(va-s2)**2,vAbs=abs(va-s2),deaths=ys.count(0)))
            if n<8:continue
            # Simulated residuals and targets never share columns. Same frozen Plan conditional population.
            begin=time.monotonic();obs=forecast(b)
            x=columns(b['hp'],ma,float(proc[i,4])*25,float(f[i,0,0]),obs)
            meta=revise(ma,x[:3]if x else None,weights['metadata']['weight'])
            plan=revise(ma,x,weights['planning']['weight'])
            yref=st.fmean(ys[2:]);sim=st.fmean(ys[:2])
            opts=dict(base=ma,meta=meta,plan=plan,sim=.75*ma+.25*sim,both=.75*plan+.25*sim,onlySim=sim)
            diagnosis.append(dict(**ident,used=int(x is not None),truth=yref,sample=sim,evidenceCost=time.monotonic()-begin,
                simulatedSeconds=sum(v['s']for v in rows[:2]),**{k:abs(v-yref)for k,v in opts.items()}))
            for j in range(3):
                target=np.array([v['c']['process'][4*j:4*j+4] for v in rows]).mean(0)
                e=(proc[i,j*4:j*4+4].numpy()-target)*[25,80,1,150]
                aux.append(dict(**ident,window=2**j,paid=abs(e[0]),hp=abs(e[1]),ongoing=abs(e[2]),front=abs(e[3])))
    print(prior,len(raw),len(scores),len(diagnosis),time.monotonic()-t)
    table('MOMENTS',raw);table('CALIBRATION',scores);table('EVIDENCE',diagnosis);table('PROCESS',aux)
    keep=[r for r in scores if r['n']>=8]
    table('MOMENT_SCORES',summary(keep,['meanAbs','debias','vScore','priorScore','vGain','vAbs']))
    table('EVIDENCE_SCORES',summary(diagnosis,['base','meta','plan','sim','both','onlySim']))
    table('V_BINS',[dict(bin=i+1,n=len(g),mu=st.fmean(t['mu']for t in g),var=st.fmean(t['var']for t in g),actual=st.fmean(t['observedVar']for t in g))
       for i,g in enumerate(np.array_split(sorted(keep,key=lambda r:r['var']),4))])
if __name__=='__main__':run()
