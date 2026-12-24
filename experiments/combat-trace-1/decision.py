"""Attach host events in program order (Rust open_plan return through first actual commitment).
No wall clock inference. Only outcomes of separately audited condition rows are retained.
"""
from statistics import fmean
def stages(q):
    w=q['world'];r=w['search_log'][0];at=r['step']
    extra=w['por']['additional']
    def at_root(rows):
        z=[s for s in rows if s['step']==at]
        assert len(z)<=1
        return z[0] if z else None
    b,c,d=map(at_root,[q['result']['b_receipts'],q['result']['c_receipts'],extra])
    assert sum(map(bool,(b,c,d)))<=1
    ev=[]
    if b or c or d:
        z=b or c or d
        if b:
            codes=[z['actor']];values=[z['quote']];samples=[z['samples']];lane='B'
        elif c:
            codes=[v['path'][0] for v in z['candidates']]
            names=[v['id'] for v in z['candidates']]
            samples=[[s for s in z['samples'] if s['candidate']==i] for i in names]
            values=[z['estimates'][i] for i in names];lane='First'
        else:
            assert 'option' not in d
            codes,values,samples=d['actions'],d['values'],d['samples'];lane='POR'
        assert all(len(a)==2 and [s['key']for s in a]==[s['key'] for s in samples[0]] for a in samples)
        assert len(set(s['key']for s in samples[0]))==2
        for code,rs,price in zip(codes,samples,values,strict=True):
            assert price==fmean(v['quote'] for v in rs)
            for s in rs:
                assert s['verified'] and not s.get('failure') and s['status']=='FirstC'
                assert s['actions'][0][1]==code and s['search']==0 and s['physical']==len(s['actions'])
        ev.append(dict(type='conditions',lane=lane,codes=codes,
                rows=[[dict(path=[a[1]for a in s['actions']],stop=s['status'],steps=s['physical']) for s in rs]for rs in samples]))
    scores=r.get('scores',[]);opts=r.get('options',[])
    if scores:
        assert len(opts)==len(scores)==r['count'] and not c and not d
        live=[i for i,o in enumerate(opts) if not o['end'].get('terminal') or o['end']['hp']>0]
        best=max(live or range(len(scores)),key=scores.__getitem__)
        ends=sum(not o['end'].get('terminal') for o in opts)
        ev.append(dict(type='score',values=scores,best=best,rows=ends,forwards=int(ends>0)))
        if 'co' in r:
            old,new,head=r['co']['local'];assert old==best
            ev.append(dict(type='local',arm='RL',old=old,new=new,head=head))
        else:new=best
    if b or c or d:
        ev.append(dict(type='prices',lane=lane,codes=codes,values=values,
            samples=[[s['quote'] for s in rs] for rs in samples],rows=sum(map(len,samples)),
            forwards=1 if d else sum(map(len,samples)),threshold=1,decision=z['chosen'],applied=z.get('applied',z['chosen']!=codes[0])))
    chosen=r.get('chosen',r.get('chance_override'))
    assert not r.get('ending_recovery')
    if chosen is not None:
        assert new==chosen
        path=opts[chosen]['actions']
    else:path=[r.get('por_decision',r.get('first_override',r['actor']))]
    actual=w['tape'][at:at+len(path)]
    assert path==actual
    ev.append(dict(type='commit',id=chosen,path=path,actor=r['actor'],scoreOnly=r.get('score_only')))
    for j,code in enumerate(actual):ev.append(dict(type='play',index=j,code=code))
    return ev
