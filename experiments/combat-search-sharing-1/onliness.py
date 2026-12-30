"""One live executable, deterministic work and public candidate generation.
Each arm runs in an independent host. Re-use never crosses hosts or roots."""
from fixedss import *
from verifyss import validate,decision,cold
from effects import ledger,menu
import random,statistics,math
def arm(code='21312',mode=2,duel=0,n=48,tau=15,budget=100,flags=None):
    if code=='legacy':value=0
    elif code=='draw2':value=6415
    else:value=6407
    extra={}
    if code not in ('legacy','draw2','raw'):
        extra=dict(SS1_LAYOUT=int(code[0]),SS1_PICK=int(code[1]),SS1_K=int(code[2]),SS1_WIDTH=int(code[3:]))
    if value:extra.update(SS1_MODE=mode,SS1_DUEL=duel,SS1_N=n,SS1_TAU=tau)
    return dict(flags=value if flags is None else flags,budget=budget,settings=extra)
def registry():
    return dict(b7=arm('legacy'),draw=arm('draw2'),same=arm(),point=arm(mode=1),
        sibling=arm(mode=12),brake=arm(mode=13),shift=arm('31312',13),
        vote=arm(mode=12,duel=1),challenge=arm(mode=13,duel=1),
        rank0=arm(mode=2,duel=4),rank1=arm(mode=12,duel=4),rank2=arm(mode=13,duel=4),
        noforce=arm('20312'),dense=arm('21304',3),four=arm('21304',2),
        plus=arm(mode=0,budget=102),fast=arm(mode=0),
        own9=arm(mode=16),cap9=arm(mode=17),cap3=arm(mode=18),
        match=arm(mode=2,budget=145),gain=arm(mode=17,budget=145),
        mix=arm(mode=13,budget=145),expanded=arm(mode=12,budget=145),
        guard0=arm(mode=2,duel=4,budget=125),guard1=arm(mode=17,duel=4,budget=125),
        drawplus=arm('draw2',budget=140))
def apply(a):return conf(a['flags'],**a['settings'])
def once(host,r,a,inspect=False,salt=None):
    q=query(r)
    with apply(a):
        t=time.perf_counter_ns()
        x=host.wide(q,once=True,step_d=r['idx'],fuel=580*a['budget'],inspect=inspect,trace=inspect,audit_salt=salt)
        span=time.perf_counter_ns()-t
    assert 's'in x,str(x.get('gap',''))[:300]
    return x,span
def smoke(tag):
    check()
    c=Counter();cfg=registry()
    records=[];verify=['b7','same','sibling','brake','vote','challenge','rank0','rank1','rank2']
    batch=sample('explore')
    cases=['w1292Boss-0','w0991Boss-0','w1041Boss-1']
    for r in batch:
        v=ledger(get('fixed/w21312/'+r['key']+'.gz'))
        if v[2][2]!=v[13][2]and r['key']not in cases:cases.append(r['key'])
        if len(cases)>=5:break
    with ExitStack()as stack:
        for name in verify:
            with closing(Client(tag))as host:
                for r in batch:
                    if r['key']not in cases:continue
                    a=cfg[name]
                    test=cases.index(r['key'])==0
                    x,_=once(host,r,a,test);s=x['s']
                    decision(s,c)
                    if test:
                        y,_=once(host,r,a,test,4970)
                        for k in ('menu','j','columns','risk','fuel','ss','laws'):assert y['s'][k]==s[k],k
                    if name=='b7':
                        y=get('base/'+r['id']+'.gz')['result']['rows'][r['at']]['s']
                        assert all(y[k]==s[k]for k in ('menu','j','columns','risk','fuel'))
                    else:
                        tab=get('matrix/em/'+r['key']+'.gz')['table']
                        dx=get('fixed/w21312/'+r['key']+'.gz');v=ledger(dx)
                        mode=a['settings']['SS1_MODE']
                        assert menu(dx)==tab['menu']==menu(x)
                        if not a['settings']['SS1_DUEL']:
                            assert v[mode][2]==s['j']
                        elif isinstance(s['ss'],dict):
                            z=s['ss'];assert z['anchor']==v[2][2]
                            if z['method']==1:assert z['rival']==v[mode][2]
                            for k,obs in enumerate(z['extra']):
                                assert obs==[tab['stages'][3][0][k][i]for i in (z['anchor'],z['rival'])]
                    if test:save(f'smoke/{tag}-{name}.gz',orjson.dumps(x))
                    records.append([name,r['key'],x['a'],s['j'],s['steps']])
            info(name,records[-1])
    info(c,save(f'smoke/{tag}.json',dict(cases=cases,records=records,counters=c)))
def timer(tag,group,names,num,reps,label,plan=None):
    check();rows=[];known={}
    configs=registry()if plan is None else plan
    variants=names.split(',')
    batch=sample(group,num)
    with ExitStack()as ctx:
        hosts={name:ctx.enter_context(closing(Client(tag)))for name in variants}
        for i,r in enumerate(batch):
            order=variants[:];random.Random(8703+i//2).shuffle(order)
            for rep in range(-int(i==0),int(reps)):
                for t,name in enumerate(order if (i+rep)%2==0 else order[::-1]):
                    a=configs[name]
                    x,ns=once(hosts[name],r,a)
                    s=x['s'];z=s.get('ss')
                    decision(s,Counter())
                    if rep<0:continue
                    key=r['key'],name
                    pre=z['before'] if isinstance(z,dict) else s['risk'][0][0]if s['risk']else s['j']
                    assert known.setdefault(key,(pre,s['j']))==(pre,s['j'])
                    rows.append(dict(key=r['key'],cell=r['cell'],donor=r['donor'],variant=name,rep=rep,
                         order=t,ns=x['ns'],wall=ns,pre=pre,post=s['j'],action=x['a'],steps=s['steps'],
                         nodes=s['nodes'],fuel=s['fuel'],columns=len(s['columns']),net=s['work']['net']))
            if i%12==11:info(label,i+1)
    for m in variants:
        v=[a for a in rows if a['variant']==m]
        print(m,len(v),*(round(statistics.mean(z[k]for z in v),1)for k in ('nodes','steps')),
              round(statistics.mean(z['ns']for z in v)*1.e-6,2))
    save(f'clock/{label}.gz',orjson.dumps(dict(tag=tag,group=group,plan={k:configs[k]for k in variants},rows=rows)))
if __name__=='__main__':
    cmd,*a=sys.argv[1:]
    if cmd=='smoke':smoke(*a)
    elif cmd=='clock':timer(*a)
    else:raise ValueError(cmd)
