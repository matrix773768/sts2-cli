"""Empirical paired-gap study. Fixed DEV before timings. No outcome filters."""
from dev8 import *
from itertools import chain
def clean(v):
    if isinstance(v,dict):return {k:clean(x)for k,x in v.items()if k not in ('spent','ns','clock','live','wall','restore_ns','queue')}
    if isinstance(v,list):return list(map(clean,v))
    return v
def decision(m):
    z=m['s']
    if z.get('forced'):return m['a'],True
    return m['a'],[z.get(k)for k in ('q','winner','rival','base','menus','expanded','evidence')]
def assert_equal(a,b):
    assert 'gap'not in a and 'gap'not in b
    assert a['entry']==b['entry']and decision(a)==decision(b)
def var(vals):
    x=mean(vals);return sum((v-x)**2 for v in vals)/(len(vals)-1)
def differences(a,first,second):
    groups=dict(a['s']['evidence'])
    x=[r[0]for r in groups[first]['traces']];y=[r[0]for r in groups[second]['traces']]
    q=[r-t for r,t in zip(x,y,strict=True)]
    return dict(count=len(x),gap=mean(q),v=var(q),separate=var(x)+var(y),x=mean(x),y=mean(y))
def fixtures(pool):
    return [[k,j,*pool[k][j]]for k,n in [('1Normal',64),('1Weak',16),('1Boss',8),('2Elite',8),('2Boss',8)]for j in range(n)]
def measure(tag,label,n=128):
    pool=cohort('dev',192)
    seq=fixtures(pool)
    fixed=dict(SCOUT,turns=3,samples=6,paired=True)
    lock=dict(tag=tag,binary=digest(binary(tag)),at=now(),cfg=fixed,size=n,positions=seq,code=pins(),
        design='Menu common. First two by fixed seed, first quote. Three cycles on four settings (prefix & common subset table factorial). Held-out seeds. Marginal variance addition and explicitly independent streams. No signature gives permission to reuse a realized action.')
    key=f'contrast/{label}'
    if not (OUT/key/'design.json').exists():save(key+'/design.json',lock)
    assert all(get(key+'/design.json')[k]==lock[k]for k in ('tag','binary','cfg','size','positions'))
    c=Counter();t0=ns()
    with closing(Host(tag))as host:
        v=next((OUT/'incidents').glob('gap-*.gz'))
        hazard=read(v)
        assert hazard['version']=='scout2'
        if not (OUT/key/'hazard.gz').exists():
            rec=[]
            for salt in (0,563175,0x41f85ad9):
                u=host.ask(**hazard['request'],cfg=hazard['cfg'],audit_salt=salt)
                assert u['entry']==hazard['r']['entry']and 'gap'not in u and (not rec or clean(rec[0])==clean(u))
                rec.append(u)
            save(key+'/hazard.gz',orjson.dumps(dict(records=rec,source=digest(v))))
            info('incident root verified',len(rec),rec[0]['won'],rec[0]['paid'])
        for idx,(k,j,i,u)in enumerate(seq):
            path=f'{key}/d{idx:03}.gz'
            if (OUT/path).exists():continue
            req,_=sample('dev',i,u)
            def ask(**kwargs):return host.ask(**req,once=True,cfg=fixed|kwargs)
            ref=ask()
            if 'gap'in ref or ref['s'].get('forced'):
                save(path,orjson.dumps(dict(status=ref.get('gap','forced'),key=ref['entry']['key'])))
                continue
            salt=host.ask(**req,once=True,cfg=fixed,audit_salt=774433)
            assert_equal(ref,salt)
            assert clean(ref)==clean(salt)
            # Verify that changing hidden conditions alone cannot affect the menu or ranking.
            other=host.ask(**req,once=True,cfg=fixed,condition=234750333)
            assert_equal(ref,other)
            # One warm call per mode before three timed rotations, plus a separate independent-key control.
            compact=[]
            for cycle in range(4):
                order=[0,1,3,2,4];shift=(idx+cycle)%5;order=order[shift:]+order[:shift]
                if idx%2:order=order[::-1]
                for arm in order:
                    start=stamp()
                    v=ask(share=arm if arm<4 else 3,paired=arm!=4)
                    times=duration(start,stamp())
                    if arm<4:assert_equal(ref,v)
                    assert v['s']['menus']==ref['s']['menus'] and v['s']['count'][:8]==ref['s']['count'][:8]
                    if cycle:compact.append([arm,v['ns'],times['wall'],times['cpu'],v['s']['clock'],v['s']['bank'],v['s']['count']])
            pair=[ref['s'][t]for t in ('winner','rival')]
            wide=[];history=[]
            for flag,code in ((True,2103631),(False,3677933)):
                big=ask(samples=n,audit=True,tag=code,paired=flag)
                assert big['s']['menus']==ref['s']['menus']
                wide.append(differences(big,*pair))
                history.append([dict(big['s']['evidence'])[j]['traces']for j in pair])
            save(path,orjson.dumps(dict(status='ok',pos=[i,u],cell=k,menu=ref['s'],pair=pair,key=ref['entry']['key'],blind=sha(raw(clean(ref))),
                   clocks=compact,samples=wide,heldout=history)))
            c[k]+=1
            if idx%8==7:info('paired',idx+1,round((ns()-t0)/1e9),c)
if __name__=='__main__':measure(sys.argv[1],sys.argv[2],int(sys.argv[3]))
