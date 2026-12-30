"""Online method costs include projection, message transfer and full replay to the public root."""
from pilotro import *
def cfg(mode,n=8,k=8,pi=0,**other):
    return dict(mode=mode,n=n,k=k,pi=pi,**other)
def arms(n,k,pi=0):
    return dict(same={},rank0=dict(arm='rank0'),B0=cfg(1,n,k,pi),
        order=cfg(2,n,k,pi),target=cfg(3,n,k,pi))
def deck():
    return dict(small=dict(**arms(8,8),strict=cfg(4),A=cfg(5,2),g1=cfg(1,8,8,3),G=cfg(1,8,8,2)),
        widepilot=dict(same={},rank0=dict(arm='rank0'),G=cfg(1,11,15,2),G8=cfg(1,7,9,2)),
        levels=dict(same={},rank0=dict(arm='rank0'),A=cfg(5,2),
            bLow=cfg(1,16,24),bMid=cfg(1,32,48),bHigh=cfg(1,64,96),
            cLow=cfg(3,8,8),cMid=cfg(3,16,16),cHigh=cfg(3,32,32),oMid=cfg(2,16,16),
            ref=cfg(1,16,16),net=cfg(1,8,12,2),gm=cfg(3,6,8,2)))
def eq(x):
    return {k:v for k,v in x.items()if k not in ('work','ro','detail')}|dict(detail={
        k:v for k,v in x.get('detail',{}).items()if k!='examples'})
def trial(tag,group,label,design,limit,lane,total):
    check()
    if group=='retest':
        import lockro
        design=lockro.locked(tag)['methods']
    elif design in deck():design=deck()[design]
    else:design=get('calib/'+design+'.json')['methods']
    rows=series(group)
    if int(limit):rows=rows[:int(limit)]
    with ExitStack()as ctx:
        hosts={name:ctx.enter_context(closing(Client('broad' if name=='G8'else tag)))for name in design}
        for i,r in enumerate(rows):
            if i%int(total)!=int(lane):continue
            out=f'path/{label}/'+r['key']+'.gz'
            if (OUT/out).exists():continue
            guard()
            order=list(design);random.Random(6011+i//2).shuffle(order)
            if i%2:order.reverse()
            def run(name,**kw):
                with environment(**design[name]):return once(hosts[name],r,**kw)
            if i==int(lane):
                for name in order:run(name)
            runs={name:run(name)for name in order}
            s=runs['same']['s'];menu=paths(s)
            if group!='retest':same(get(original(r))['s'],s)
            for name,rec in runs.items():
                a=rec['s'];assert paths(a)==menu
                assert a['menu'][a['j']][0][0]==rec['a']
                if 'detail' not in a:verifyss.decision(a,Counter())
            save(out,orjson.dumps(dict(r=r,tag=tag,order=order,methods=design,runs=runs)))
            info(label,i,r['key'],[round(runs[k]['wall']/1e6)for k in design],[runs[k]['s']['j']for k in design])
def repeats(tag,design,group,label,count):
    if design in deck():cfgs=deck()[design]
    elif group=='retest':
        import lockro
        cfgs=lockro.locked(tag)['methods']
    else:cfgs=get('calib/'+design+'.json')['methods']
    for name,config in cfgs.items():
        if config.get('mode',0)==0:continue
        with environment(**config,rev=1),closing(Client('broad'if name=='G8'else tag))as lab:
            for r in series(group)[:int(count)]:
                k=r['key'];a=get(f'path/{label}/'+k+'.gz')['runs'][name]['s']
                dst=f'invariance/{label}/{name}/{k}.gz'
                if (OUT/dst).exists():continue
                b=once(lab,r,inspect=True,audit_salt=4933)['s']
                assert eq(a)==eq(b),(name,k)
                save(dst,orjson.dumps(b))
        info('reversed',name)
if __name__=='__main__':
    cmd,*a=sys.argv[1:]
    if cmd=='run':lanes(int(a[-1]),'part',*a[:-1])
    elif cmd=='part':trial(*a)
    elif cmd=='check':repeats(*a)
    else:raise ValueError(cmd)
