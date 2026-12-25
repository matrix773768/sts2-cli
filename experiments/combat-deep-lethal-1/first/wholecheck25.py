"""Independent FULL tape and equal-cell validation of continuous interventions."""
from cold_lethal import *
def cluster(rows,rep=5000):
    keys=sorted({x[0]for x in rows})
    ix={m:i for i,m in enumerate(keys)};cells=sorted({x[1]for x in rows})
    n=len(keys);k=len(cells)
    y=np.zeros((n,k,4));t=np.zeros((n,4))
    for m,cell,d in rows:
        vec=[*d,1]
        y[ix[m],cells.index(cell)]+=vec;t[ix[m]]+=vec
    effect=lambda z:z[...,:3]/z[...,3:]
    orig=y.sum(0);weights=effect(orig)
    rng=np.random.default_rng(25122026);boots=[]
    if n>=40:
        # Condition on each represented stratum being non-empty. No imputation for empty cells.
        while len(boots)<rep:
            a=rng.integers(0,n,size=(50,n))
            c=np.zeros((50,n));np.add.at(c,(np.arange(50)[:,None],a),1)
            q=(c@y.reshape(n,-1)).reshape(50,k,-1)
            keep=(q[:,:,3]>0).all(axis=1)
            boots.extend(effect(q[keep]).mean(axis=1))
        boots=boots[:rep]
    result=dict(n=len(rows),donors=n,cells=dict(zip(cells,weights.tolist())),balanced=weights.mean(axis=0).tolist(),
       donor=effect(t).mean(0).tolist(),raw=effect(orig.sum(0)).tolist(),complete=len(boots))
    if boots:result['interval']=np.quantile(boots,[.025,.975,.95],axis=0).tolist()
    return result
def audit(v,arm,r):
    a=v['raw'];w=a['world'];t=w['tape'];events=v['events'];steps=0
    assert w['world']==a['seed']
    obs={p['step']:p for p in w['night']}
    reasons=Counter();stamps=[]
    for e in events:
        assert e['j']==steps
        reasons[e['reason']]+=1;z=e.get('parent')
        if z:
            assert obs[steps]==z['submission']['public']
            seq=z['submission']['committed']or[z['submission']['lead']]
            if e['detail']is not None:
                g=e['detail']
                assert g['force']==t[:steps] and g['pub']==obs[steps] and g['menus']['P']==z
                seq=g['arms'][arm]['seq'];stamps.append(g['stamp'])
            if e['reason']=='protected_win':
                assert any(o['actions']==e['seq']and o['end'].get('terminal')and o['end']['hp']>0 for o in z['options'])
            else:assert seq==e['seq']
        assert t[steps:steps+len(e['seq'])]==e['seq'][:len(t)-steps]
        steps+=len(e['seq'])
    assert steps>=len(t) and len(t)==w['steps'] and not w['por']['counts'][0]
    if not a['verified']:
        assert a['status']=='ActionLimit';return None
    f,=w['settled'];p=a['proof'];o=a['offset']
    assert a['verification']=='FULL' and p['actual']and p['outside']
    assert f['win']==(f['hp']>0)and f['enc']==r['enc']and f['room']==r['room']
    assert t==[x[1] for x in f['actions']]
    assert p['settlement']['status']=='verified'and all(f[k]==p['settlement'][k]for k in ('cs','entry','win','after','hp','potions'))
    assert p['trace']['settlements'][-1]==[o+len(t)-1,f['hp']]and p['boundary']['end']==w['ov_end']
    assert p['extra']['submitted']==p['extra']['passed']
    for k in 'bc':assert p['counts'].get(k+'_submitted',0)==p['counts'][k+'_passed']
    return dict(win=int(f['win']),end=f['hp'],drink=f['potions'],entry=f['entry'],discard=sum(q[2].startswith('DiscardPotion')for q in f['actions']),
       id=sig(t),steps=len(t),cost=v['cpu'],wall=v['wall'],triggers=len(stamps)if arm in ('Plan','Eval')else reasons['eligible'],reasons=reasons)
def stream(path):
    done=read(path/'done.json')
    assert done['start']==fh(path/'start.json')
    for m,h in done['files'].items():
        f=path/'parts'/(m+'.gz');assert h==fh(f)
        chunk=read(f);assert chunk['start']==done['start']
        for i,v in chunk['rows']:yield i,m,v
def run(tag):
    f=D/tag;s=read(f/'start.json')
    ledger=[];bound={}
    for i,m,v in stream(f):
        r=v['r'];assert r['world_key']==m
        assert i not in bound
        bound[i]=r;res={k:audit(a,k,r)for k,a in v['items'].items()}
        assert sorted(res)==sorted(s['arms'])
        if res['Plan'] and not res['Plan']['triggers'] and res['P']:assert res['Plan']['id']==res['P']['id']
        ledger.append(dict(m=m,cell=r['act']+'/'+r['room'],prior_loss=v['prior_loss'],arms=res,i=i))
    rows=[bound[i]for i in range(s['count'])]
    ledger.sort(key=lambda z:z['i'])
    assert s['hash']==sig(rows) and len(bound)==s['count']
    if not s['dev']:assert rows==read(D/'whole.gz')[:s['count']]
    report=dict(n=len(rows),source=fh(f/'done.json'),table=record(f/'scores.gz',ledger),reader=fh(Path(__file__)),arms={},pairs={})
    for k in s['arms']:
        x=[r['arms'][k]for r in ledger if r['arms'][k]]
        report['arms'][k]=dict(n=len(x),missing=len(rows)-len(x),mean=np.mean([v['end']for v in x]),death=sum(1-v['win']for v in x),
         trigger=sum(bool(v['triggers'])for v in x),multiple=sum(v['triggers']>=2 for v in x),drink=sum(v['drink']for v in x),
         discard=sum(v['discard']for v in x),cost_ms=np.mean([v['cost']for v in x])/1e6,p95_ms=np.percentile([v['cost']for v in x],95)/1e6,
         loss_tail=np.percentile([v['entry']-v['end']for v in x],[95,99]).tolist())
        if k=='Plan':continue
        groups=defaultdict(list);ct=Counter()
        for z in ledger:
            a=z['arms']['Plan'];b=z['arms'][k]
            if not a or not b:continue
            ct['saved'if a['win']>b['win']else 'lost'if a['win']<b['win']else 'both_win'if a['win']else 'both_dead']+=1
            for name,test in [('all',True),('trigger',a['triggers']),('prior_loss',z['prior_loss']),('boss2',z['cell']=='2/Boss')]:
                if test:groups[name].append([z['m'],z['cell'],[a['end']-b['end'],b['win']-a['win'],a['drink']-b['drink']]])
        report['pairs'][k]=dict(counts=ct,**{name:cluster(g)for name,g in groups.items()})
    record(f/'verified.json',report)
    print(tag,report['arms'],report['pairs']['P']['all']['balanced'])
if __name__=='__main__':run(sys.argv[1])
