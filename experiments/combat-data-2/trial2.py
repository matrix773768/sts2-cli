"""Original reference and raw recovery smoke."""
from native2 import *
def run(mode=None):
    if mode=='audit':
        import verify2
        from sources2 import Inputs
        r=Inputs();p=read(W/'plan.json')
        verify2.setup()
        validation={}
        for i in (3996,0,1,2,3,4,5,6,7):
            q=read(W/'dry'/f'wire_{i}.gz')
            result,*_=verify2.verify(r[i],raw(q['payload']),p['plan'],p['contract']['cfg'],q['menu'])
            rec=orjson.loads(result)
            validation[i]=rec['witnesses']['binary64']
            print(i,rec['native_count'])
        freeze(W/'binary64.json',dict(verified=validation,files={n:digest(E/n)for n in ('policy2.py','verify2.py')}))
        return
    if mode=='outbound':
        import policy2
        from sources2 import Inputs
        r=Inputs()
        expected=policy2.equiv(read(W/'dry/diag3996.gz'))
        ref=read(W/'reference/normal.gz')['items']
        rows={i:r[i]for i in (3996,0,1,2,3,4,5,6,7)}
        policy2.setup()
        for pos,t in rows.items():
            payload,menu,*_=policy2.online(t,True)
            assert payload is not None,menu
            z=orjson.loads(payload)
            assert z['meta']==(expected if pos==3996 else ref[str(t['id'])]['base'])
            print(pos,len(z['outbound']),len(z['meta']['picks']))
            freeze(W/'dry'/f'wire_{pos}.gz',dict(menu=menu,payload=z))
        return
    if mode and mode.startswith('diag'):
        import policy2
        from sources2 import Inputs
        t=Inputs()[int(mode[4:])]
        dest=target(W/'dry'/(mode+'.gz'))
        policy2.setup()
        z=policy2.decide(board(t))
        publish(dest,z)
        return
    if mode=='recover':
        import policy2
        from sources2 import Inputs
        db=Inputs()
        trouble=db[3468]
        good=[db[0],db[1]]
        reference=read(W/'reference/normal.gz')['items']
        policy2.setup()
        bad,error,*rest=policy2.online(trouble)
        assert bad is None and 'f.view().combat' in error and 'exited Plan host'in error,error
        print(error[-320:],flush=True)
        pairs=[]
        for t in good:
            v,info,_,_=policy2.online(t)
            assert v is not None,info
            z=orjson.loads(v)
            assert z['meta']==reference[str(t['id'])]['base']
            pairs.append(sig(z['meta']))
        publish(W/'fixtures'/f'rebirth-{time.time_ns()}.json',dict(trouble=trouble['id'],error=error,same=pairs))
        print('new pipe intact',len(pairs))
        return
    if mode is not None:
        import policy2
        return policy2.run_test(mode)
    src=boot();src.h.setup()
    with closing(src.h.pv.Verify())as v,closing(Pipe(F11)) as obs,closing(Pipe(PR))as pr:
        for t in read(W/'demo.gz')[:2]:
            x=read(W/f"dry/{t['id']}.gz")
            b=x['b'];tape=x['result']['world']['tape']
            f,=v.probe(**src.h.pv.hdr(b),init=True)
            e=dict(frame=f,prefix=b)
            proof=src.truth7.cold(v,e,b,x)
            counts=src.truth7.validate_native(x,proof)
            u=proof['native']
            a=obs(**src.h.pv.hdr(b),tape=tape,solve=False)
            z=pr(**src.h.pv.hdr(b),tape=tape,depth=0,trace=True)
            publish(W/f"dry/{t['id']}_proof.gz",dict(full=proof,counts=counts,f11=a,pr4=z))
            print(t['id'],len(a['cuts']),len(tape),u['settled'],proof['elapsed']*1e-9,counts)
