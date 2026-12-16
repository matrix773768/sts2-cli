"""Verify engineering controls, audit receipts, raw assignment coverage and cost boundaries."""
from rp_export7 import *
from rp_query7 import audit,makeq,ENG,FIX
from rp_audit7 import AUDIT
from collections import defaultdict

def controls():
    roots=fast(ENG/'sources.json.gz')
    checks={}
    for reg,(base,u,v) in roots.items():
        assert len(base['negatives'])==7 and all(base['negatives'])
        assert u['seed'] in read(PLAN)['order']['engineering']+read(PLAN)['old']['engineering']
        for e in ALL[reg]:
            f=ENG/(e+'.json.gz')
            b=fast(f)
            c=b['summary']
            assert (reg,e)==(c['reg'],c['e'])
            for i,x in enumerate(b['data']):
                h='full' if i<2 else max(1,u['start']['max']//2)
                q,a=makeq(u,[i%2],e,h,'qualify',i%2)
                assert audit(u,[i%2],q,a,x['proof'],x['offers'])==x['label']
            for x in [b['actual']]+list((b['old'] or {}).values()):
                assert x['proof']['verified'] and not x['proof']['invalid']
            for k in ('actions','after','fight'):
                assert b['data'][0]['proof'][k]==b['actual']['proof'][k]
                if b['old']:
                    assert b['old']['raw']['proof'][k]==b['old']['new']['proof'][k]
            if b['aba']:
                for x,picks in zip(b['aba'],([0,0],[3,1],[0,0]),strict=True):
                    q,a=makeq(v,picks,e,'full','aba',0)
                    assert audit(v,picks,q,a,x['proof'],x['offers'])==x['label']
                def invariant(row):
                    label=row['label']
                    return dict(label,counts={k:v for k,v in label['counts'].items() if not k.endswith('_ns')})
                assert invariant(b['aba'][0])==invariant(b['aba'][2])
                for k in ('entry','actions','after','fight'):
                    assert b['aba'][0]['proof'][k]==b['aba'][2]['proof'][k]
            checks[e]=dict(controls=1+2*bool(b['old'])+len(b['aba']),ref=pin(f),n=c['n'],real=b['actual']['proof']['verified'],
                           engineering=u['seed'],old=c['legacy'],rejected=base['negatives'])
    put(OUT/'entrance.json.gz',dict(encounters=checks,backend={k:pin(JOB/k/'backend.json')
        for k in (STAGE,'stage7carry','stage7carry2')},policy=sha(POLICY),head=HEAD,limits=fast(JOB/'limits.json')))
    print('gates',len(checks),sum(x['controls'] for x in checks.values()),flush=True)

def collect():
    names=fast(WEIGHTS)['meta']['names']+['dev','probe']+TEST
    full={}
    logs=[]
    costs=[]
    for name in names:
        lock=fast(PH/name/'closed.json.gz')
        audit=fast(AUDIT/(name+'.json.gz'))
        assert lock['complete'] and audit['lock']==pin(PH/name/'closed.json.gz')
        assert set(audit['blocks'])==set(lock['refs'])
        tot=Counter()
        by=defaultdict(Counter)
        for t in items(name):
            k=sig(t)
            if k in lock.get('missing',{}):continue
            d=receipt(t)
            assert lock['refs'][k]==pin(locations(t)[1])
            st=problem(t['id'])
            assert (st['origin'],st['role']) in [(a,b) for a in ('natural','H') for b in ('train','held','dev','late')]
            n=len(d['rows'])
            tot.update(audit['blocks'][k])
            labels=d['rows']
            pool=by[(st['act'],st['origin'],st['kind'],t['enemy'])]
            pool.update(groups=1,n=n,bytes=d['payload']['bytes'],prefix=st['step']*n,all_dead=int(not any(v['won'] for v in labels)),
                        all_win=int(all(v['won'] for v in labels)),net=sum(v['net'] for v in labels),wins=sum(v['won'] for v in labels),
                        play=sum(v['play'] for v in labels),verify=sum(v['verify'] for v in labels),actions=sum(v['n'] for v in labels))
        for (a,o,u,e),cost in sorted(by.items()):
            costs.append(dict(group=name,act=a,origin=o,kind=u,enemy=e,**cost))
        assert dict(tot)==audit['summary']
        for f in (DATA/name).glob('*/failed*.json.gz'):
            x=fast(f)
            t=x['cfg']['t']
            logs.append(dict(group=name,id=t['id'],enemy=t['enemy'],partial=len(x['partial']),ref=pin(f),
                    final='accepted_retry' if sig(t) in lock['refs'] else 'missing',error=x['error'][-1250:]))
        full[name]=audit
        print(name,tot['fights'],flush=True)
    write_csv(OUT/'workload.csv',costs)
    put(OUT/'audit.json.gz',full)
    put(OUT/'exceptions.json.gz',logs)
    origins=[]
    for p in sorted(SOURCE.glob('*/*.json')):
        x=fast(p)
        if not isinstance(x,dict) or 'status' not in x:continue
        if x.get('file'):open_pin(x['file'])
        origins.append(dict(x,ref=pin(p)))
    print('origin receipts',len(origins),flush=True)
    put(OUT/'origins.json.gz',origins)

if __name__=='__main__':
    gate(500000000)
    if 'controls' in sys.argv:controls()
    if 'collect' in sys.argv:collect()
