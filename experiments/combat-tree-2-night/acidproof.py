"""Ordinary control and native episode audits. No visits to quarantined cases."""
from dosefast import *
import coldframe
def groups():
    spec=get('dose3/plan.json')
    assert spec['keys']==KEYS
    xs=panel()
    for k in KEYS.split(','):
        for a,config in spec['arms'].items():
            v=get(f'dose3/{k}-{a}.gz');assert v['ok'] and v['cfg']==config
            yield k,xs[k],a,'dose3',v
def native():
    setup56();summary=[]
    with closing(gates8.Probe('g3'))as test,closing(Life())as bare:
        for k,r,a,src,v in groups():
            guard()
            req=r['prefix'];cmd=[t['index']for t in v['steps']]
            t=test(**req,actions=cmd);f=bare(**req,actions=cmd,history=True)
            coldframe.prior(f[0])
            for x,y in zip(t,f,strict=True):assert x=={j:y[j]for j in x}
            q=coldframe.audit(v,r['frame']|v['facts'],f)
            assert q['drink']<=1
            revealed=''
            for i,p in enumerate(v['steps']):
                if p['a']==82:
                    assert p['den']==16038 and p['num']==1
                    v0=t[i+1]['board']['hand'][-3:]
                    revealed=','.join(w['kind']for w in v0)
                    assert revealed==','.join(names(v['steps'][i+1]['s']))
            d=v['calls'][0]['d']
            summary.append(dict(rank=k,room=r['room'],area=r['area'],arm=a,**q,
                 first=' '.join(map(str,d['word'].to_bytes(d['length'],'little'))),raw=d['raw'],opened=d['d1'],miss=d['issue'],
                 turns=v['turns'],revealed=revealed,wall_ms=v['whole']/1e6,cpu_ms=v['cpu']/1e6))
    table('ACID-NATIVE.csv',summary)
    print(len(summary),sum(q['commands']for q in summary),sum(q['decisions']for q in summary))
def reprice():
    setup56()
    with service('v58')as h:
        rows=[]
        for k,r,a,src,v in groups():
            g=admit(r['frame']|v['facts'])
            assert list(g.init)==v['initial']['state']and list(g.code)==v['initial']['code']
            cfg=Setup(**v['cfg'])
            for t in v['calls']:
                x=quote2(h,v['initial'],cfg,0,v['steps'][t['index']]['s'])
                assert x['F']==t['offers']
                assert all(decode(x)[p]==t['d'][p] for p in 'j word length fee draw turn quote exact m state'.split())
            rows.append(dict(rank=k,arm=a,calls=len(v['calls']),offers=sum(len(t['offers'])for t in v['calls'])))
        print(len(rows),sum(q['calls']for q in rows))
        table('ACID-PRICES.csv',rows)
def controller():
    d=get('tritest3/lock.json')
    seen=set();stats=Counter();played=Counter();by=[]
    for i,p in enumerate(d['items']):
        v=get(f'tritest3/{i}.gz');assert v['ok']
        q=v['row'];assert q['i']==i
        b=v['steps'][0]['frame']['board']
        cells=b['hand'][-3:];names0=[c['kind']for c in cells]
        assert q['grant'].split(',')==names0
        assert q['ticket']==ticket(cells)
        seen.add(q['ticket']);stats.update(names0)
        if q['played']:played.update(q['played'].split(','))
        by.append(q)
    assert set(played)<=set(stats)and len(stats)==78
    flags=[dict(kind=name,area=c,observed=stats[name],used=played[name])for c in SERIES for name in book()['groups'][c]]
    print(len(by),len(seen),len(stats),len(played),sum(played.values()))
    table('ACID-TRIPLES.csv',by);table('ACID-CARDS.csv',flags)
def regression():
    import coastplus as cp
    cp.ready()
    cp.coastprice.check('v58','proof64','ACID-OLD',cp.current,cp.subset)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
