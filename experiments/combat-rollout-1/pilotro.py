"""End-to-end continuation controls on the same fixed pair, with independent b7 outcomes."""
from anchorsro import *
def series(group):return roots('dev')[:12] if group=='S'else roots(group)
def fixed(host,r,ids,n,variant,domain,i,**kw):
    assert 0<=i<65536 and 0<=domain<4096 and 0<n<65536
    q=query(r)
    t=time.perf_counter_ns()
    z=host.wide(q,test_ro=ids,base_ro=(0xec<<56)+(domain<<44)+(i<<28),n_ro=n,v_ro=variant,**kw)
    elapsed=time.perf_counter_ns()-t
    assert 'runs'in z and z['slots']==ids and z['loaded']==1 and len(z['runs'])==n,str(z)[:450]
    assert paths(get(original(r))['s'])==z['paths']
    return dict(z,wall=elapsed)
def same(a,b):
    for k in ('menu','j','columns','nodes','risk','fuel','ss','steps','exact','approx'):
        assert a.get(k)==b.get(k),k
def smoke(tag,lane,total):
    check()
    with ExitStack()as ctx:
        host=ctx.enter_context(closing(Client(tag)))
        alt=ctx.enter_context(closing(Client(tag)))
        ref=ctx.enter_context(closing(Client('release1')))
        for i,r in enumerate(series('S')):
            if i%int(total)!=int(lane):continue
            out='S/'+tag+'/'+r['key']+'.gz'
            if (OUT/out).exists():continue
            ids=pairs(r)
            with environment():
                x=once(host,r,inspect=i<3,trace=i<3)
                same(get(original(r))['s'],x['s'])
                counts=Counter();verifyss.decision(x['s'],counts)
                variants={}
                for v in range(4):
                    opt=dict(trace_ro=i<3,diff_ro=i<3,match_ro=True)
                    s=fixed(host,r,ids,2,v,110,i,**opt)
                    y=fixed(host,r,ids,2,v,110,i,audit_salt=77709,reverse_ro=True,**opt)
                    def values(col):return [z[:7]+z[9:]for z in col]
                    assert list(map(values,s['runs']))==list(map(values,y['runs'][::-1]))
                    variants[v]=s
                if i<3:
                    for f,g in zip(variants[1]['runs'],variants[2]['runs']):
                        for u,v in zip(f,g):
                            for a,b in zip(u[9][1:],v[9][1:]):
                                assert a[-1][:2]==b[-1][:2]
                                if a[0]!=b[0]:break
            with environment('rank0'):
                a=once(alt,r);b=once(ref,r);same(a['s'],b['s'])
                verifyss.decision(a['s'],counts)
            save(out,orjson.dumps(dict(r=r,ids=ids,run=x,rank=a,variants=list(variants.values()),counts=counts)))
            info(r['key'],x['s']['j'],a['s']['j'],[round(v['wall']*1e-6,2)for v in variants.values()])
def compare(tag,group,n,limit,label,lane,total):
    check()
    rows=series(group)
    if int(limit):rows=rows[:int(limit)]
    d={'dev':180,'S':120,'hard':220}[group]
    with environment(),closing(Client(tag))as host:
        for i,r in enumerate(rows):
            if i%int(total)!=int(lane):continue
            out=f'pair/{label}/'+r['key']+'.gz'
            if (OUT/out).exists():continue
            ids=pairs(r)
            guard()
            samples={};order=list(range(4));random.Random(30031+i).shuffle(order)
            for v in order:
                samples[v]=fixed(host,r,ids,int(n),v,d,i)
            t=[round(samples[v]['wall']/1e6,2)for v in range(4)]
            trace=[]
            if group=='hard':
                trace=[fixed(host,r,ids,2,v,d,i,trace_ro=True)for v in range(4)]
            save(out,orjson.dumps(dict(r=r,ids=ids,tag=tag,n=int(n),order=order,samples=[samples[j]for j in range(4)],traces=trace)))
            info(group,i,r['key'],t)
def replace(tag,group,variant,limit,label,lane,total):
    check()
    with environment(risk=variant),closing(Client(tag))as host:
        for i,r in enumerate(series(group)):
            if i%int(total)!=int(lane) or (int(limit)and i>=int(limit)):continue
            out=f'risk/{label}/'+r['key']+'.gz'
            if (OUT/out).exists():continue
            y=once(host,r);x=get(original(r))['s']
            a=y['s']
            for k in ('menu','fuel','nodes','commits'):assert a[k]==x[k]
            if x['risk']:assert a['risk'][0][0]==x['risk'][0][0]
            verifyss.decision(a,Counter())
            save(out,orjson.dumps(dict(r=r,tag=tag,variant=int(variant),**y)))
            info(r['key'],x['j'],a['j'],len(a['columns']),round(y['ns']/1.e6,1))
if __name__=='__main__':
    cmd,*a=sys.argv[1:]
    if cmd=='run':lanes(3,*a)
    else:dict(smoke=smoke,compare=compare,risk=replace)[cmd](*a)
