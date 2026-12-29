"""Development-only controls on real noninitial information sets. Never transmit proof material to a policy."""
from blind8 import *
from contrast8 import decision
from pairs8 import pct
def guard_price(v):
    assert not v.get('gap')and v['entry']['key']
    x=v['s']
    if 'winner'not in x:return
    m=len(x['menus']);n=x['n']
    assert x['legal']>=2 and m>=2 and len(x['q'])==m and x['count'][6]==m*n
    assert x['winner']!=x['rival']
    assert max(abs(k)for q in x['q']for k in q[1:4])<10000
    assert v['a']==x['menus'][x['winner']][0]
    for j,p in x['evidence']:
        assert sum(p['depth'])==sum(p['times'])==sum(p['first'])==n
        assert p['sum'][6]+p['sum'][7]<=n
        if p['traces']:
            assert len(p['traces'])==n
            assert abs(sum(u[0]for u in p['traces'])/n-x['shortlist'][2][j])<1e-7
    for a,b in x['diverse']:assert 1<=a<=n and 1<=b<=n
def fingerprint(v):
    if v['s'].get('forced'):return v['entry'],v['a']
    return v['entry'],v['a'],{k:v['s'][k]for k in ('winner','rival','q','menus','diverse','window','evidence','shortlist','base','expanded','count','interrupt')}
def hidden(tag,label,n,baseline,event):
    from interactions8 import cases
    base='redteam/'+label
    order=cohort('dev',192)
    records=[]
    for cell in CELLS:
        for t,p in enumerate(order[cell][:n]):
            # Half non-initial decisions, regardless of whether the exposure is favorable.
            z=get(f'p2/dev/{p[0]:04}.gz')['world']
            count=len(z['settled'][p[1]]['actions'])
            offset=(int(sha(raw(['where',p]))[:10],16)%count)if t%2 else 0
            records.append(dict(kind=cell,req=p,offset=offset,mode=t%2))
    for i,j,k,_ in cases():records.append(dict(kind=k,req=[i,j],offset=0,mode=1))
    v=read(next((OUT/'incidents').glob('gap-*.gz')))
    assert v['version']=='scout2'
    records.append(dict(kind='top',offset=0,mode=1))
    priors=[baseline,event]
    design=dict(at=now(),sources=pins(),records=records,policies=priors,tag=tag,exe=digest(binary(tag)))
    if not (OUT/base/'design.json').exists():save(base+'/design.json',design)
    assert all(get(base+'/design.json')[k]==design[k] for k in ('exe','policies','records'))
    freq=Counter()
    with closing(Host(tag))as host:
        for i,p in enumerate(records):
            name=f'{base}/s{i:04}.gz'
            if (OUT/name).exists():continue
            if p['kind']=='top':req=v['request']
            else:
                req,_=sample('dev',*p['req'])
                w=get("p2/dev/%04d.gz"%p['req'][0])['world']
                req['prefix']=w['tape'][:len(req['prefix'])+p['offset']]
            cfg=priors[p['mode']]
            alt=int(sha(raw(['scrub',i]))[:15],16)
            anchors=[{},dict(condition=alt),dict(audit_salt=alt+1),dict(condition=alt+2,audit_salt=alt+3)]
            tests=[host.ask(**req,cfg=cfg,once=True,**params)for params in anchors]
            for z in tests:
                guard_price(z)
                if fingerprint(tests[0])!=fingerprint(z):
                    save(f'incidents/pre-{label}-{i}.gz',orjson.dumps(dict(req=req,params=anchors,observed=tests)))
                    raise ValueError(('public mismatch',i,p))
            x=host.ask(**req,cfg=dict(cfg,audit=True),once=True)
            guard_price(x)
            if not x['s'].get('forced'):
                for k in ('menus','q','winner','rival','window','base','diverse','count'):
                    assert x['s'][k]==tests[0]['s'][k]
            freq['n']+=1
            freq['noninitial']+=p['offset']!=0
            freq['forced']+=bool(x['s'].get('forced'))
            freq['choice']+=bool(x['entry']['first']['board']['choice'])
            save(name,orjson.dumps(dict(opts=anchors,changed=[sha(orjson.dumps(fingerprint(y),option=orjson.OPT_SORT_KEYS))for y in tests],audit=x)))
            if i%64==63:info('redteam',i+1,freq)
    info('redteam',len(records),freq)
def smoke(tag,baseline,event):
    pool=cohort('dev',192)
    with closing(Engines(tag))as eng:
        for k in CELLS:
            p=pool[k][0]
            r=from_p2(eng.v.probe,'dev',p)
            assert r['prefix']['room']==k[1:]
            for name,policy in [('P',None),('T',dict(baseline,math=True)),('K',event)]:
                z=eng.call(r,name,policy)
                result=physical(dict(id='dev',slot=0,donor=r['donor'],cell=k,source='dev'),r,name,z)
                status=result['status']
                assert status=='FULL',status
                info(k,name,z['settled'],round(z['whole']/1e6,2),int('math'in z))
if __name__=='__main__':
    step,tag,label,config=sys.argv[1:5]
    a=get(f'candidates/{config}.json')
    assert a['tag']==tag
    if step=='hidden':hidden(tag,label,int(sys.argv[5]),a['U'],a['K'])
    elif step=='bench':smoke(tag,a['U'],a['K'])
    else:raise ValueError('mode')
