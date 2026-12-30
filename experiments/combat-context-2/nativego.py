"""Interleaved, full entry to settlement. Each service has its own lab and verifier."""
from hostactive import *
from tenport import Connection
import verifyss
TRANSFER={'T':0,'off':0,'pair':1,'fix':2,'defend':3,'extend':8}
def setup():
    api.pv.ac.OUT=api.pv.h.OUT=hp.live.OUT=pn.old.OUT=OUT
    pn.old.time=pn.Stems()
def lineup():
    t=get('roles.json')['groups']['t'];col=[]
    for k in get('pilot.json')['keys']:
        r=t[k.split('-')[0]]
        if not any(s['cell']==r['cell']for s in col):col.append(r)
    col.extend(t[k]for k in ('w1002Boss','w1601Boss','w1002Elite'))
    return col
def play(batch,op,lane,total):
    setup()
    if batch=='dev':
        rows=lineup()
        methods=['P','T','off','fix','pair','defend','extend','floor','reduced','same','joint4','rank']
        cut=12
    else:
        from lockactive import locked
        cfg=locked()
        rows=get('plan.json')['native']
        methods=cfg['native'];cut=cfg['cut']
    with ExitStack()as group:
        main=op!='cold'
        if main:
            tenhosts={k:group.enter_context(closing(Connection(k)))for k in ('confirm1','tr1')}
        ref=group.enter_context(closing(api.pv.Verify()))
        if main:
            hosts={}
            for m in methods:
                if m=='P'or m in TRANSFER:continue
                host=group.enter_context(closing(nc.Client('b7')))
                if m!='b7':host.path=exe('q1')
                hosts[m]=host
        for i,r in enumerate(rows):
            if i%int(total)!=int(lane):continue
            dest=f"entrance/{batch}/{op}/{r['id']}.gz"
            if (OUT/dest).exists():continue
            guard()
            root=api.pv.from_p2(ref.probe,'dev',(r['i'],r['j']))
            q=req(r);assert q==api.hdr(root['prefix'])
            names=methods.copy()
            random.Random(513703+i).shuffle(names)
            out={}
            if op!='main':
                a=get(f"entrance/{batch}/main/{r['id']}.gz")
                assert a['r']==r and root['prefix']['entry']==a['entry']
                names.reverse()
            for m in names:
                guard()
                if not main:
                    y=a['runs'][m]
                    if y['status']!='complete':
                        out[m]=dict(gap=y.get('failed'));continue
                    z=y['result']
                    assert verifyss.cold.physical_replay(ref.probe,q,z)==root['frame']
                    assert z['paid']==sum(z['fees']) and len(z['fees'])==len(z['tape'])
                    u=orjson.loads(orjson.dumps(z))
                    for row in u.get('rows',[]):
                        if row.get('s')and isinstance(row['s'].get('ss'),dict)and 'orders'in row['s']['ss']:row['s']['ss']=None
                    checks=verifyss.validate(dict(result=u))if u['arm']in ('H','M')else {}
                    ref.independent(root,u)
                    out[m]=dict(checks=checks,win=z['won'],hp=z['settled'],actions=len(z['tape']),paid=z['paid'],pot=z['drink'])
                    continue
                if m=='P':
                    z=ref.original(root)
                    y=dict(result=z,ns=z['whole'],status='complete')
                elif m in TRANSFER:
                    y=tenhosts['confirm1'if m=='T'else'tr1'].run(r,TRANSFER[m])
                else:
                    setting='same'if m in ('floor','reduced')else m
                    with conf()if m=='b7'else options(setting,False,cut):
                        y=hosts[m].fight(q,**(dict(fuel={'floor':1500,'reduced':16000}[m])if m in ('floor','reduced')else {}))
                    if y['status']=='complete':
                        assert y['result']['arm']in (('H','M')if r.get('compat')else('H',))
                        ref.independent(root,y['result'])
                    else:info('gap',m,r['id'],str(y)[-400:])
                if op=='inverse':
                    prev=a['runs'][m];assert prev['status']==y['status']
                    if y['status']=='complete':aligned(prev,y)
                    out[m]=y['ns']
                else:out[m]=y
                info(op,r['id'],m,y.get('result',{}).get('settled'),round(y['ns']/1.e6))
            if op=='main':
                if 'off'in out:aligned(out['off'],out['T'])
                if 'pair'in out:aligned(out['pair'],out['fix'])
            save(dest,orjson.dumps(dict(r=r,runs=out,order=names,entry=root['prefix']['entry'],enc=root['prefix']['enc'])))
def aligned(a,b):
    assert all(a['result'][k]==b['result'][k]for k in ['tape','paid','won','settled','drink'])
def compact():
    setup()
    from lockactive import locked
    cfg=locked()
    with options(cfg['primary'],False,cfg['cut']),closing(nc.Client('b7'))as x,closing(api.pv.Verify())as check:
        x.path=exe('q1')
        for r in get('plan.json')['compact']:
            dest='compact/'+r['id']+'.gz'
            if (OUT/dest).exists():continue
            y=x.fight(req(r),True)
            assert y['status']=='complete'and y['result']['arm']=='M'
            orig=historical('base/'+r['id']+'.gz')['result']
            root=api.pv.from_p2(check.probe,'dev',(r['i'],r['j']))
            check.independent(root,y['result'])
            assert all(y['result'][v]==orig[v]for v in ('arm','won','settled','tape'))
            verifyss.validate(orjson.loads(orjson.dumps(y)))
            save(dest,orjson.dumps(y))
            info('M',r['id'],y['result']['settled'])
if __name__=='__main__':
    op,*args=sys.argv[1:]
    if op=='lane':play(*args)
    elif op=='compact':compact()
    else:lanes(int(args[1]),'lane',args[0],op)
