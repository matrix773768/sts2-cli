"""Empirical paired-conditional study. Intervals are over keyed rollouts on each single physical root,
never over the much smaller population of donors. Blank identity prediction is an offline diagnostic."""
from nbase import *
from ncp import csvtext
from statistics import mean
import numpy as np,math,itertools
def support(v):
    # Count ordered physical cards, then coarsen names only for the report.
    mult=[]
    for k,n in v[0]['bag'].items():mult.extend([k]*n)
    n=len(v[0]['draw'])
    assert all(x['bag']==v[0]['bag'] and len(x['draw'])==n for x in v)
    freq=Counter(itertools.permutations(mult,n))
    seen=Counter(tuple(z['draw'])for z in v);assert not set(seen)-set(freq)
    pred=Counter()
    for k,z in enumerate(v):
        for fold in ['all','attacks','names']:
            group=None if fold=='all' else z['attacks'] if fold=='attacks' else z['draw']
            rows=[t for j,t in enumerate(v) if j%2!=k%2 and
                  (fold=='all' or (fold=='attacks'and t['attacks']==group)or(fold=='names'and t['draw']==group))]
            if not rows:pred[fold+'_unseen']+=1;continue
            for field in ['can_kill','hold','lead','action']:
                label=Counter(str(x[field])for x in rows).most_common(1)[0][0]
                truth=str(z[field])
                if label!=truth:
                    pred[fold+'_'+field]+=1
                    if field in ('can_kill','hold')and truth=='1':pred[fold+'_'+field+'_miss']+=1
    prob={k:n/sum(freq.values())for k,n in freq.items()}
    headers=['can_kill','hold','lead','action']
    meta=dict(n=len(v),cards=len(mult),draws=n,physical=sum(freq.values()),names=len(freq),seen=len(seen),
       mass=sum(p for k,p in prob.items() if seen[k]),tv=sum(abs(prob[k]-seen[k]/len(v)) for k in prob)/2,
       repeats=len(v)-len({q['observed']for q in v}),actions=len({str(x['action'])for x in v}),winlines=sum(t['can_kill'] for t in v),
       held=sum(t['hold']for t in v),open_steps=mean(t['open']for t in v),open_ms=mean(t['refresh']for t in v)/1e6)
    for mask in ['all','attacks','names']:
        for label in ['unseen',*headers,'can_kill_miss','hold_miss']:meta[mask+'_'+label]=pred[mask+'_'+label]
    return meta,[dict(face=' '.join(k),multiplicity=freq[k],p=prob[k],n=seen[k],
               loss=mean(x['loss']for x in v if tuple(x['draw'])==k)if seen[k]else None,
               actions=len({tuple(x['action'])for x in v if tuple(x['draw'])==k})) for k in sorted(freq)]
def describe(tag):
    p=T/'chance'/tag;g=read(p/'verified.json')
    assert fh(p/'records.gz')==g['records'] and fh(p/'done.gz')==g['manifest']
    o=read(p/'records.gz');roots=read(p/'spec.gz')['roots']
    effects=[];res=[];dis=[];detailed=[];bootstrap=np.random.default_rng(261225)
    for r in roots:
        i=r['i'];group=r['root']+'/'+str(i)
        m={label:o[group+'/'+label] for label in r['paths']}
        baseline=m['P'];size=len(baseline);boots=bootstrap.integers(size,size=(8192,size))
        def add(label,v):
            delta=np.array([[a['loss']-t['loss'],t['win']-a['win'],a['resource']-t['resource'],a['now']-t['now'],a['next']-t['next']]for a,t in zip(baseline,v,strict=True)],dtype=float)
            lo,hi=np.quantile(delta[:,0][boots].mean(axis=1),[.025,.975])
            rec=dict(group=group,arm=label,n=size,parent_loss=mean(t['loss']for t in baseline),loss=mean(t['loss']for t in v),
                      saved=delta[:,0].mean(),low=float(lo),high=float(hi),now=delta[:,3].mean(),through_next=delta[:,4].mean(),
                      rescued=int((delta[:,1]>0).sum()),lost=int((delta[:,1]<0).sum()),wins=sum(t['win']for t in v),
                      paid=mean(t['resource']for t in v),saved_items=delta[:,2].mean(),physical=mean(t['physical']for t in v),
                      cpu_ms=mean(t['cpu']for t in v)/1e6,policy_ms=mean(t['price']for t in v)/1e6,
                      B=sum(t['b']for t in v),C=sum(t['c']for t in v),D=sum(t['d']for t in v))
            if label!='P':print(group,label,round(rec['saved'],3),tuple(round(j,3)for j in [lo,hi]),rec['rescued'],rec['lost'])
            effects.append(rec)
        for label,v in m.items():
            add(label,v)
            if 'draw'in v[0]:
                params,probs=support(v)
                dis.append(dict(group=group,arm=label,**params))
                detailed.extend(dict(group=group,arm=label,**q)for q in probs)
        # Selection sees one half of the condition keys. Valuation always uses the opposite half.
        if tag.startswith('reveal'):
            oof=[];choices=[]
            for test in [0,1]:
                selected=min(m,key=lambda k:mean(x['loss']for x in m[k][1-test::2]))
                choices.append(selected)
            for j in range(size):oof.append(m[choices[j%2]][j])
            add('crossfit_'+'_'.join(choices),oof)
        res.append(dict(group=group,enc=r['row']['enc'],master=r['row']['master'],paths=r['paths'],
                        turn=r['pub']['board']['round'],sequence=r['force'],hits={name:v[0]['run']for name,v in m.items()}))
    put(p/'effects.csv',csvtext(effects))
    if dis:put(p/'draw.csv',csvtext(dis));put(p/'faces.csv',csvtext(detailed))
    put(p/'report.json',dict(arms=res,proof=fh(p/'verified.json'),script=fh(Path(__file__))))
if __name__=='__main__':describe(sys.argv[1])
