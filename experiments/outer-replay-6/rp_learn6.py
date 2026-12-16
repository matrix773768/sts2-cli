"""Menu contrasts under a fixed public continuation. No action target from a best suffix."""
from domain6 import *
from public6 import simple,cardvec,qx,qfit,ranker
from rp_value6 import *
from rp_extend6 import DOSE
from rp_batch6 import BUDGET,PLAN,PHASE,rows,checked
from itertools import combinations
from statistics import fmean
from copy import deepcopy

FROZEN=MODEL/'frozen.json.gz'
PUBLIC=DES/'public.json.gz'
LABELS=MODEL/'pairs.json.gz'

def target(group):
    out=[]
    for key in ('won','z'):
        out.extend(fmean(r[key] for r in group if r['enemy']==e) for e in BOSSES)
    return out

def paired(s,z):
    return rows(s,z,'paired')+rows(s,z,'repeat')

def data():
    samples=[]
    for tag in ('two','paired'):
        for s,seq,k,n in read(PHASE/(tag+'.json.gz'))['tasks']:
            assert k==tag
            u=checked(s)
            y=target(paired(s,seq) if tag=='paired' else rows(s,seq,tag))
            samples.append(dict(seed=s,role=u['role'],x=state_at(u,seq),y=y,seq=seq,source=tag))
    pairs=[]
    for r in read(PLAN)['rows']:
        s=r['seed']
        u=checked(s)
        for j,g in enumerate(r['branches']):
            obs=[paired(s,z) for z in g['options']]
            t=[[r['enemy'],r['actor'],r['key']] for r in obs[0]]
            assert all([[r['enemy'],r['actor'],r['key']] for r in v]==t for v in obs)
            labels=[]
            for a,b in combinations(range(4),2):
                v=[int(x['won'])-int(y['won']) for x,y in zip(obs[a],obs[b])]
                groups=[[d for d,k in zip(v,t) if k[0]==e] for e in BOSSES]
                se=float(np.sqrt(sum(np.var(q,ddof=1)/len(q) for q in groups))/3)
                labels.append(dict(a=a,b=b,observed=v,delta=fmean(v),first=fmean(v[:6]),repeat=fmean(v[6:]),se=se))
            pairs.append(dict(seed=s,step=j,role=r['role'],prefix=g['prefix'],options=g['options'],
                keys=t,labels=labels,p=[fmean(int(x['won']) for x in v) for v in obs],
                state=state_at(u,g['prefix']),menu=menu(u['menus'][j])))
    return samples,pairs


def summarize_dev(pairs,policies):
    stats=[]
    for r in pairs:
        if r['role']!='dev':
            continue
        p=r['p']
        for name,fn in policies.items():
            scores=np.array(fn(r['state'],r['menu'],r['step']))
            i=int(scores.argmax())
            strict=[l for l in r['labels'] if l['delta']]
            wins=sum((scores[l['a']]-scores[l['b']])*l['delta']>0 for l in strict)
            stats.append(dict(seed=r['seed'],step=r['step'],arm=name,pick=i,p=p[i],loss=max(p)-p[i],
                direction=int(wins),strict=len(strict),skip=int(i==3)))
    return stats

def learn():
    gate(300000000)
    c=time.process_time()
    folds=read(DOSE)['folds']
    samples,pairs=data()
    if not LABELS.exists():
        put5(LABELS,dict(pairs=pairs,synthetic=samples,plan=pin(PLAN),
            phases=[pin(PHASE/(t+'.json.gz')) for t in ('two','paired','repeat')]))
    assert pairs==read(LABELS)['pairs']
    warm=Value(read(WARM)['model'])
    synth=[x for x in samples if x['role']=='train']
    supervised=[r for r in pairs if r['role']=='train']
    assert {x['seed'] for x in synth}==set(folds['train'])=={x['seed'] for x in supervised}
    raw_data=raw()
    assert not {r['seed'] for r in raw_data+synth}&set(folds['held']+folds['dev'])
    combined=raw_data+synth
    value=fit(combined)
    resource=fit(combined,True)
    cold=qfit(supervised,None)
    q=qfit(supervised,warm)
    assert q['nonzero']>0 and q['rms']<q['null']
    policies=dict(rule=simple,V=greedy(Value(value)),Q=ranker(q,warm),Qcold=ranker(cold,None),
        resource=greedy(Value(resource)),V0=greedy(warm))
    curve=[]
    for n in sorted({3,6,len(folds['train'])}):
        sub=[r for r in supervised if r['seed'] in folds['train'][:n]]
        fit_n=qfit(sub,warm)
        curve.extend(dict(donors=n,**r) for r in summarize_dev(pairs,{'Q':ranker(fit_n,warm)}))
    report=summarize_dev(pairs,policies)
    train_stats=dict(q={k:v for k,v in q.items() if k not in ('coef','worlds')},
        cpu=time.process_time()-c,worlds=folds['train'],dev=report,curve=curve)
    print(train_stats['q'],flush=True)
    print(put5(FROZEN,dict(V=value,Q=q,Qcold=cold,resource=resource,stats=train_stats,
        labels=pin(LABELS),warm=pin(WARM),dose=pin(DOSE),code=sha(HERE/'rp_learn6.py'))))

def locked():
    obj=read(FROZEN)
    assert obj['warm']==pin(WARM) and obj['dose']==pin(DOSE)
    return dict(rule=simple,V=greedy(Value(obj['V'])),Q=ranker(obj['Q'],Value(read(WARM)['model'])))

def public():
    policies=locked()
    output=[]
    held=read(DOSE)['folds']['held']
    checks=0
    for s in held:
        u=checked(s)
        z={}
        for name,fn in policies.items():
            seq,trace=rollout(u,fn)
            for j in range(len(seq)):
                # Rotate every unopened menu, replace hidden metadata with nonsense,
                # also truncate to no future. Re-run to this exact same public prefix.
                alt=deepcopy(u)
                alt.update(seed=-1,attempt=-1,tape=[],ref={},first_step=-1)
                for m in alt['menus']:
                    m.update(history=-10,old_base=-12,step=99999)
                for m in alt['menus'][j+1:]:
                    m['options']=m['options'][1:3]+m['options'][:1]+m['options'][3:]
                for k in (len(seq),j+1):
                    alt['menus']=alt['menus'][:k]
                    copy,ev=rollout(alt,fn)
                    assert trace[:j+1]==ev[:j+1] and seq[:j+1]==copy[:j+1]
                    checks+=1
            z[name]=dict(seq=seq,trace=trace)
        z['history']=dict(seq=[m['history'] for m in u['menus']])
        output.append(dict(seed=s,source=sig(u),choices=z))
    print('independent public locks',len(output),'leakage probes',checks,flush=True)
    print(put5(PUBLIC,dict(locked=now().isoformat(),rows=output,checks=checks,frozen=pin(FROZEN))))

if __name__=='__main__':
    if not FROZEN.exists():
        learn()
    public()
