"""New host per method. The independent native bridge verifies the tapes."""
from nativecx import *
from fixedcx import locked
import verifyss
def validate(result):
    # Legacy validator reserves "ss" dict for duel. Keep our audit sidecar
    # outside that schema. A separate checker validates the CX corrections.
    y=orjson.loads(orjson.dumps(result))
    for row in y.get('rows',[]):
        z=row.get('s')
        if z and isinstance(z.get('ss'),dict) and 'log'in z['ss']:z['ss']=None
    return verifyss.validate(dict(result=y))
def fight(op,lane,total):
    cfg=locked()
    methods=cfg['methods']
    with ExitStack()as ctx:
        ref=ctx.enter_context(closing(api.pv.Verify()))
        if op!='cold':hosts={m:ctx.enter_context(closing(Client()))for m in methods}
        for i,r in enumerate(get('sample.json')['check']):
            if i%int(total)!=int(lane):continue
            k=f"native/{op}/{r['id']}.gz"
            if (OUT/k).exists():continue
            guard()
            root=api.pv.from_p2(ref.probe,'dev',(r['i'],r['j']))
            q=req(r);assert q==api.hdr(root['prefix'])
            order=list(methods)+['P'];random.Random(36910+i).shuffle(order)
            if op=='reverse':order.reverse()
            if op!='main':
                a=get(f"native/main/{r['id']}.gz")
                assert a['r']==r and root['prefix']['entry']==a['entry']
            result={}
            for m in order:
                if op=='cold':
                    y=a['runs'][m]
                    if y['status']!='complete':
                        result[m]=dict(failure=y.get('failed'));continue
                    z=y['result']
                    assert verifyss.cold.physical_replay(ref.probe,q,z)==root['frame']
                    assert z['paid']==sum(z['fees']) and len(z['fees'])==len(z['tape'])
                    result[m]=dict(checks=validate(z),win=z['won'],hp=z['settled'],actions=len(z['tape']),paid=z['paid'],pot=z['drink'])
                    continue
                if m=='P':
                    v=ref.original(root);y=dict(status='complete',result=v,ns=v['whole'])
                else:
                    with settingcx(m):y=hosts[m].fight(q,**({'fuel':59160}if m=='more'else {}))
                    if y['status']=='complete':
                        assert y['result']['arm']=='H'
                        ref.independent(root,y['result'])
                if y['status']!='complete':info('gap',r['id'],m,str(y)[-340:])
                if op=='reverse':
                    assert all(y['result'][m1]==a['runs'][m]['result'][m1]for m1 in ['won','paid','tape','settled','drink'])
                    result[m]=y['ns']
                else:result[m]=y
            save(k,orjson.dumps(dict(r=r,order=order,entry=root['prefix']['entry'],enc=root['prefix']['enc'],
                 freeze=digest(OUT/'freeze.json'),runs=result)))
            info(op,r['id'],len(result))
if __name__=='__main__':
    if sys.argv[1]=='lane':fight(*sys.argv[2:])
    else:lanes(3,'lane',sys.argv[1])
