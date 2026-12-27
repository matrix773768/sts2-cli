"""Read every recorded battle in a fresh audit host, with independent
decision comparison and full checked recovery of word boundaries."""
from series4 import *
def audit(group):
    cfg=valid()
    assert get('lock.json')['scripts']['review4.py']==pin(HOME/'review4.py')
    (OUT/'cold').mkdir(exist_ok=True)
    plan=get(group+'/plan.json')
    assert plan['lock']==pin(OUT/'lock.json') and plan['ids']==cfg[group] and plan['arms']==arms(group)
    root=OUT/'cold'/group
    root.mkdir(exist_ok=True)
    totals=Counter()
    def part(k):
        ledger=Counter()
        with ExitStack() as stack:
            hosts={a:stack.enter_context(service('reader',a)) for a in sorted(set(map(which,arms(group))))}
            for r in sel(group,cfg)[k::cfg['workers']]:
                rank=r['rank']
                rec=get(group+'/'+rank+'.gz')
                assert rec['key']==r['key'] and len(rec['rolls'])==plan['tails']
                count=Counter()
                same={}
                for i,t in enumerate(rec['rolls']):
                    starts=set()
                    assert set(t)==set(arms(group))
                    for a,b in t.items():
                        tag=mode(a)
                        assert b['salt']==number('outer4',r['key'],i)
                        assert b['wall']>=b['ns']>0 and b['cpu']>=0
                        count['incomplete']+=1-b['won']
                        steps=b['steps']
                        count['runs']+=1
                        count['paid']+=b['paid']
                        count['drinks']+=drinks(b)
                        count['steps']+=len(steps)
                        count['actions']+=len(actions(b))
                        count['choices']+=sum(q[13] for q in steps)
                        count['fallback']+=sum(bool(q[-1]) for q in steps)
                        n=cfg['rollouts'].get(a,24)
                        # All student choices plus one independent whole field
                        # trajectory per expensive arm and entry.
                        full=a not in SEARCH or i==0 or any(s[-1] for s in steps)
                        ans=send(hosts[which(a)],'check',r,tag if full else 'record',n,b['salt'],len(steps),*(v[2] for v in steps))
                        assert ans['B']==[[b['paid'],b['won'],b['last']]]
                        assert sum(q[5] for q in steps)==b['paid']
                        for j,(d,line) in enumerate(zip(steps,ans['D'],strict=True)):
                            assert d[:11]==line[:11]
                            if full:
                                count['verified_choices']+=d[13]
                                assert line[11]==d[-1]
                            if not j:starts.add(tuple(d[:2]+d[8:13]))
                            q=unpack(d)
                            assert 0<=q['ix']<q['count']<=12
                            if a not in SEARCH:assert not q['trials'] and not q['plans'] and not q['walks']
                            if a=='mu':assert not q['ix'] and not q['calls']
                            if a in SEARCH and q['auto']:assert q['trials']==n*q['count']
                            if q['cuts']:assert q['ix']==0
                            key=(a,q['state'])
                            if key in same:
                                assert same[key]==d[:17]
                                count['reobserved']+=1
                            else:same[key]=d[:17]
                    assert len(starts)==1
                ledger.update(count)
                save(root/f'{rank}.json',dict(sha=pin(OUT/group/(rank+'.gz')),counts=count))
        return ledger
    with ThreadPoolExecutor(6) as pool:
        for record in pool.map(part,range(cfg['workers'])):totals.update(record)
    print(group,totals)
    save(root/'summary.json',totals)
if __name__=='__main__':
    for group in sys.argv[1:]:audit(group)
