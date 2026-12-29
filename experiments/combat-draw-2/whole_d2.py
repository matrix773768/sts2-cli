"""Fresh plays, no reuse across controllers. Only the b7 execution supplies common roots."""
from cohort2 import *
import random
from freeze_d2 import lock,ARM,TAG,COST
ARMS=['P','b','fixed','test']
def worker(group,lane,total):
    guard(True)
    practice=group=='pilot'
    pin='pilot'if practice else lock()
    entries=[r for r in panel(group) if not practice or r['id']in ('p1Weak-0','p2Normal-0')]
    c=Counter()
    with ExitStack()as ctx:
        v=ctx.enter_context(closing(api.pv.Verify()))
        host={a:ctx.enter_context(closing(Client('b7'if a=='b'else TAG)))for a in ARMS[1:]}
        for i,r in enumerate(entries):
            if i%total!=lane:continue
            key='series/'+r['id']+'.gz'
            if (OUT/key).exists():assert get(key)['lock']==pin;continue
            guard()
            b=api.pv.from_p2(v.probe,'dev',(r['i'],r['j']))
            q=req(r);assert api.hdr(b['prefix'])==q
            order=ARMS[:];random.Random(673+i//2).shuffle(order)
            if i%2:order.reverse()
            results={}
            for a in order:
                if a=='P':
                    z=v.original(b)
                    results[a]=dict(status='complete',result=z,ns=z['whole'])
                    continue
                with setting(D2=0 if a=='b'else ARM,D2_FUEL=100,D2_K=4,D2_TRACE=0,D2_PRICE=0,D2_OUT=''):
                    x=host[a].fight(q,take=a=='b',fuel=580*(COST if a=='test'else 100))
                if a=='b':
                    if not practice:
                        path='base/'+r['id']+'.gz'
                        if (OUT/path).exists():
                            prev=get(path)
                            assert x['status']==prev['status']
                            if 'result'in x:assert x['result']['tape']==prev['result']['tape']
                        else:save(path,orjson.dumps(x))
                    if practice:assert x['result']['tape']==get('base/'+r['id']+'.gz')['result']['tape']
                    x.pop('roots',None)
                if x['status']=='complete':
                    u=x['result'];v.independent(b,u)
                    c.update(hp.verify12.validate(orjson.loads(orjson.dumps(x))))
                    if practice:assert hp.verify12.cold.physical_replay(v.probe,q,u)==b['frame']
                else:info('gap',r['id'],a,x.get('failed'),str(x.get('trace',''))[-180:])
                results[a]=x
            save(key,orjson.dumps(dict(lock=pin,id=r['id'],order=order,entry=b['prefix']['entry'],enc=b['prefix']['enc'],runs=results)))
            if i//total%3==0 or practice:info(i,r['id'],{k:v.get('result',{}).get('settled')for k,v in results.items()})
    info(lane,c)
if __name__=='__main__':
    if sys.argv[1]=='worker':worker('confirm',int(sys.argv[2]),int(sys.argv[3]))
    elif sys.argv[1]=='pilot':worker('pilot',0,1)
    else:
        n=int(sys.argv[1]);assert 1<=n<=3;lock()
        partition(range(n),lambda x:['worker',str(x),str(n)],slots=n)
