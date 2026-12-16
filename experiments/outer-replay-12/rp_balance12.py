"""Source balance, attrition ledger and physical accounting at the final common dosage."""
from domain12 import *
from rp_table12 import *
from rp_native12 import done,files
from rp_second12 import dest
from rp_pool12 import DOSE,SOURCE
from statistics import fmean

def stats():
    with (RES/'composition.csv').open(encoding='utf8') as f:data=list(csv.DictReader(f))
    pools=['Natural-Card','Mix-Card','Mix-K4','dev']
    balance=[]
    for fields in ['act','region','act region band','act region band tier','act region band enemy']:
        bins=[]
        for name in pools[:2]:
            c=Counter()
            for r in data:
                if r['pool']!=name:continue
                t=dict(r,tier=r['enemy'].split('_')[-1])
                c[tuple(t[k] for k in fields.split())]+=int(r['n'])
            bins.append(c)
        a,b=bins
        assert sum(a.values())==sum(b.values())
        balance.append(dict(fields=fields,natural=len(a),mix=len(b),both=len(a&b),aligned=sum((a&b).values()),
                      overlap=sum((a&b).values())/sum(a.values())))
    table('balance.csv',balance)
    sources=[]
    for g in ('pilot','pilot2','train','dev','held','transfer'):
        d=fast(SOURCE/g/'manifest.json.gz')
        for x in d['items']:
            s=x['seed']
            assert fast(SOURCE/g/f'{s}.json')==x
            row=dict(seed=s,group=g,status=x['status'],fights=x.get('n'),steps=x.get('steps'),cpu=x.get('cpu'),
                receipt=x.get('file',{}).get('sha256'))
            if x['status']=='technical':
                failure,=[p for p in (JOB/'failures').glob('*.json.gz') if fast(p)['seed']==s]
                row.update(detail=sha(failure),evidence='outside projection' if 'projection' in x['error'] else 'policy tape')
            sources.append(row)
    table('origin_ledger.csv',sources)
    data=fast(JOB/'model/information.json.gz')
    prior=fast(DOSE)['sets']
    sets={'mix':'Mix-Card','natural':'Natural-Card','k4':'Mix-K4'}
    cut=[]
    for group,arm in sets.items():
        actual=set(data['arms'][arm])
        for x in sorted(set(prior[group])-actual):
            reason='K1' if x in data['removed']['K1'] else 'K3' if x in data['removed']['K3'] else 'hash trim'
            cut.append(dict(group=group,id=x,reason=reason))
    table('removed.csv',cut)
    n,m,k=[set(data['arms'][key]) for key in ('Natural-Card','Mix-Card','Mix-K4')]
    assert k<=m and len(k)*4==len(n)==len(m)
    unique=4*len(n|m)+12*len(k)
    cc=sum(fast(done(g))['total']['battles'] for g in ['K1','K3'])
    assigned=sum(fast(done(g))['scheduled'] for g in ['K1','K3'])
    total=16*len(n)
    labels=dict(assigned=assigned,valid=cc,used=unique,across_arms=total,discarded_after_balance=cc-unique,
         shared_natural=4*len(n&m),shared_abs=4*len(m),shared_k4=4*len(k),saved=total-unique,
         physical_difference=total-assigned,source_worlds=len({s.split('_')[0] for s in n|m}))
    assert labels['saved']==sum(v for t,v in labels.items() if t.startswith('shared_'))
    emit('accounting.json',labels)
    # Preserve usable zero-signal observations. Never condition training on these diagnostics.
    rows=[]
    for g in ('K1','K3','dev'):
        side=fast(dest(g))
        for t,x in zip(fast(files(g))['questions'],side['results'],strict=True):
            if x[0] is None:continue
            y=np.array(x[0]).reshape(4,-1,2)
            owner=t['id']
            rows.append(dict(phase=g,id=owner,seed=t['seed'],tier=t['enemy'].split('_')[-1],
                act=t['act'],source=t['tag'],natural=owner in n,mix=owner in m,four=owner in k,
                all_dead=bool(y[:,:,1].all()),three_flat=bool(np.ptp(y[:3,:,0].mean(1))==0)))
    summary=[]
    for g,group in [('K1','natural'),('K1','mix'),('dev','dev')]:
        for a in range(1,4):
            for tier in ('ELITE','BOSS'):
                subs=[r for r in rows if r['phase']==g and (g=='dev' or r[group]) and r['act']==a and r['tier']==tier]
                if subs:summary.append(dict(group=group,act=a,tier=tier,n=len(subs),worlds=len({r['seed'] for r in subs}),
                       all_dead=sum(r['all_dead'] for r in subs),three_flat=sum(r['three_flat'] for r in subs)))
    table('information.csv',summary)
    print('cost',labels,flush=True)
if __name__=='__main__':
    gate(0,False)
    stats()
