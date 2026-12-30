"""Fresh native episodes and FULL cold action verification in separate processes."""
from trialsro import *
cold=verifyss.cold
def design(tag,label):
    if label=='solo':
        return 'dev',dict(mu=cfg(6),F=cfg(7),G=cfg(8)),digest(OUT/'sample.json')
    if label.startswith('dev'):
        return 'dev',get('calib/'+label+'.json')['methods'],digest(OUT/f'calib/{label}.json')
    import lockro
    assert label=='live'
    x=lockro.locked(tag)
    return 'retest',x['methods'],digest(OUT/'freeze.json')
def run(tag,label,limit,lane,total):
    check()
    group,methods,receipt=design(tag,label)
    with ExitStack()as ctx:
        checkup=ctx.enter_context(closing(api.pv.Verify()))
        hosts={name:ctx.enter_context(closing(Client('broad'if name=='G8'else tag)))for name in methods}
        for i,r in enumerate(entries(group)):
            if i%int(total)!=int(lane)or (int(limit)and i>=int(limit)):continue
            path=f"native/{label}/{r['id']}.gz"
            if (OUT/path).exists():
                assert get(path)['receipt']==receipt
                continue
            guard()
            root=api.pv.from_p2(checkup.probe,'dev',(r['i'],r['j']))
            q=req(r);assert q==api.hdr(root['prefix'])
            order=list(methods)
            if label!='solo':order+=['P']
            random.Random(8489+i//2).shuffle(order)
            if i%2:order.reverse()
            results={}
            for name in order:
                if name=='P':
                    v=checkup.original(root)
                    x=dict(status='complete',result=v,ns=v['whole'])
                else:
                    with environment(**methods[name]):
                        x=hosts[name].fight(q)
                    if x['status']=='complete':
                        assert x['result']['arm']=='H'
                        checkup.independent(root,x['result'])
                if x['status']!='complete':info('gap',name,r['id'],x.get('failed'),str(x.get('trace',''))[-250:])
                results[name]=x
            save(path,orjson.dumps(dict(tag=tag,r=r,receipt=receipt,methods=methods,order=order,enc=root['prefix']['enc'],
                 entry=root['prefix']['entry'],runs=results)))
            info(label,i,r['id'],[(name,y.get('result',{}).get('settled'),round(y['ns']/1e6))for name,y in results.items()])
def replay(tag,label,limit,lane,total):
    check()
    from reviewro import verify_result
    group,methods,receipt=design(tag,label)
    with closing(api.pv.g.Probe('g3'))as probe:
        for i,r in enumerate(entries(group)):
            if i%int(total)!=int(lane)or (int(limit)and i>=int(limit)):continue
            path=f"native/{label}/{r['id']}.gz"
            out=f"cold/{label}/{r['id']}.json"
            if (OUT/out).exists():continue
            x=get(path)
            assert x['r']==r and x['receipt']==receipt and x['methods']==methods
            assert set(x['runs'])==set(x['order'])==set(methods)|({'P'}if label!='solo'else set())
            root=api.pv.from_p2(probe,'dev',(r['i'],r['j']))
            q=req(r);assert q==api.hdr(root['prefix'])
            assert x['entry']==root['prefix']['entry']and x['enc']==root['prefix']['enc']
            counts=Counter();claims={}
            for name,y in x['runs'].items():
                if y['status']!='complete':
                    claims[name]=dict(failed=y.get('failed','technical'));continue
                full=y['result']
                assert cold.physical_replay(probe,q,full)==root['frame']
                verify_result(full,methods.get(name,{}),counts)
                claims[name]=dict(actions=len(full['tape']),paid=full['paid'],win=full['won'],hp=full['settled'],pots=full['drink'])
            save(out,dict(evidence=digest(OUT/path),receipt=receipt,results=claims,counts=counts))
            info(label,r['id'],len(claims))
if __name__=='__main__':
    cmd,*args=sys.argv[1:]
    if cmd=='run':lanes(int(args[-1]),*args[:-1])
    else:dict(play=run,cold=replay)[cmd](*args)
