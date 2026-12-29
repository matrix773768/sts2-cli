"""Development-only nested horizon study. Includes same-batch deep reference and fresh deeper prices."""
from experiments8 import *
from contrast8 import fixtures
from fork8 import pivot
from opening8 import context
def inputs():
    pool=cohort('dev',192)
    targets=[]
    for k,j,i,u in fixtures(pool)+[['2Normal',j,*pool['2Normal'][j]]for j in range(64)]:
        targets.append(dict(cell=k,case=j,req=[i,u],front=[],group='ordinary'if k in ('1Normal','1Weak','2Normal')else'hard'))
    cases=defaultdict(list)
    for k,j,r in context('value2'):
        a=r['arms'];p=pivot(a['U'],a['E'])
        if p:
            cases[k].append(dict(cell=k,case=j,req=r['pos'],front=p['front'],group='disagreement',key=p['key'],pair=sorted([p['i'],p['j']]),menus=p['menus']))
    for k in CELLS:
        rows=sorted(cases[k],key=lambda x:sha(raw(['t8-difference',x['key']])))
        targets+=rows[:8]
    return targets
def profile(tag,label,size=320):
    assert size%20==0 and size>=80
    verify()
    base='spectrum/'+label
    cases=inputs()
    fixed=COMMON|dict(samples=6,turns=2,paired=True,tag=884135557)
    cfg=PAIR|dict(samples=size,portion=1.,audit=True,tag=257825389)
    plan=dict(at=now(),tag=tag,exe=digest(binary(tag)),code=pins(),targets=cases,cfg=cfg,first=fixed,
        design='Choose the closest two by cheap screen (or a pre-existing common-menu disagreement). Paired held-out frames. Score 2, 3 and 4 successive turn boundaries in the same trajectory. Hold last half apart. End those that terminate. No outcome selection.')
    if not (OUT/base/'design.json').exists():save(base+'/design.json',plan)
    assert all(get(base+'/design.json')[k]==plan[k] for k in ('tag','targets','exe','cfg','first'))
    t0=time.time()
    donors=registry('dev')
    with closing(Host(tag))as host:
        for i,r in enumerate(cases):
            path=f'{base}/item{i:03}.gz'
            if (OUT/path).exists():continue
            req,entry=sample('dev',*r['req'])
            req['prefix']+=r['front']
            donor=sha(donors[r['req'][0]]['master'].encode())[:16]
            init=host.ask(**req,cfg=fixed,once=True)
            assert not init.get('gap')
            summary=init['s']
            if summary.get('forced'):
                save(path,dict(donor=donor,forced=True));continue
            switched=False
            if 'pair'in r:
                assert r['key']==init['entry']['key']
                switched=summary['menus']!=r['menus']
            pair=sorted([summary['winner'],summary['rival']])if switched or 'pair'not in r else r['pair']
            o=host.ask(**req,cfg=cfg|dict(spectrum=pair),once=True)
            assert not o.get('gap')and o['entry']==init['entry']
            v=o['s']
            assert v['menus']==[summary['menus'][k]for k in pair]
            marks=v['window'][2]
            assert len(marks)==size and sorted(v['window'][0])==list(range(size))
            for j,(q,head)in enumerate(v['spectrum']):
                tail=dict(v['evidence'])[j]
                for w in (q,head,tail):
                    assert len(w['traces'])==sum(w['depth'])==size
                assert abs(mean(x[0]for x in q['traces'])-v['q'][j][2])<1e-8
                assert abs(mean(x[0]for x in tail['traces'])-v['q'][j][3])<1e-8
            if i%20==0:
                # Verify nested recording against the actual independent fixed-depth driver.
                for h in (2,3,4):
                    ctrl=host.ask(**req,cfg=fixed|dict(tag=cfg['tag'],turns=h,samples=10,audit=True),once=True)
                    for j,a in enumerate(pair):
                        ch=v['spectrum'][j][h-2] if h<4 else dict(v['evidence'])[j]
                        assert dict(ctrl['s']['evidence'])[a]['traces']==ch['traces'][:10]
            save(path,orjson.dumps(dict(donor=donor,enc=entry['enc'],switched=switched,pair=pair,result=v,duration=o['ns'],start=summary)))
            if (i+1)%32==0:info('spectrum',i+1,round(time.time()-t0,2))
    info('done',len(cases))
if __name__=='__main__':profile(sys.argv[1],sys.argv[2])
