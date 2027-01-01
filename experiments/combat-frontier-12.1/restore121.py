"""One end-to-end public decision plus two new-world Plan continuations from bytes."""
from integrity121 import required,binding,verify,KEY
from play121 import *
from replay121 import recheck,Probe
from tickets121 import job
from fixed11 import same
from case121 import history,trainlink
def restore(record=False):
    binding()
    assert verify(read(W/'v4/fault/assets.gz')['files'],required())=='ok'
    frozen=read(W/'confirm.json');eng=install(ARMS)
    m=eng['M'].m
    raw=read(old.W/f'fixed/{KEY}.gz');live0=read(W/f'decisions/{KEY}.gz');t=raw['t']
    plan=read(W/f'tickets/accept/{KEY}.gz');r=plan['r'];b=rt.a.entry(raw['r'])
    accepted=read(W/f'results/link_{KEY}.gz')
    link=history(m,KEY)
    assert trainlink()==read(W/'results/chain.gz')['training']
    for lane in ('base','changed'):
        for x,y in zip(link[lane]['values'],accepted['pricing'][lane]['values'],strict=True):
            assert x==y or abs(x-y)<.0002
    prices={};proofs={}
    prior=read(W/f'offline/{KEY}.gz');frame=read(F/f'aligned2/{KEY}.gz')
    for a in ARMS:
        unit=eng.get(a)
        if a=='H':unit.trials=frame['trials']
        fresh=same(raw,unit);assert fresh['pick']==prior[a]['pick']
        err=max(abs(u-v)if u!=v else 0 for u,v in zip(fresh['c'],prior[a]['c'],strict=True))
        assert err<=.0002
        prices[a]=[fresh['pick'],err]
    ctl=read(W/'v4/audit/tickets.gz')['proof'][KEY]
    examples=read(W/f'examples/{KEY}.gz')
    restored=[]
    with closing(Probe('pr4'))as pr:
        for z in plan['rows']:
            p=recheck(pr,r['id'],z,[len(r['prefix']),z['key']])
            assert [z['key'],z['side'],*p]in ctl
            if z['key']==accepted['key']:
                x=pr(r['id'],z['tape'],trace=True,fork=[len(r['prefix']),z['key']])
                example=next(t for t in examples if (t['side'],t['key'])==(z['side'],z['key']))
                assert sig(x)==example['native']
                cuts=[(f['i'],c)for f in x['trail']for c in f['cuts']]
                assert sig(cuts[0][1][0])==example['c']
                marker=x['trail'][cuts[1][0]+1]
                assert dict(marker['b']['powers']).get('Strength',0)==example['stock']
                restored.append(z)
    assert len(restored)==2
    calls={};seals=[]
    # No call below reads external evidence. Only public state and in-memory model handles.
    with closing(rt.connect())as host:
        for a in ARMS:
            now=live(host,eng,a,b,dict(audit_force=t['prefix']))
            base=live0['arms'][a];stage=first(now,t);hist=base['trace']['f6']['result7']
            assert stage['pick']==hist['pick']and stage['focus']==hist['focus']and now['tape']==base['tape']
            e=max(abs(x-y)if x!=y else 0 for u,v in zip(stage['steps'],hist['steps'],strict=True)
                  for x,y in zip(u['values'],v['values'],strict=True))
            assert e<=.0002
            calls[a]=[stage['pick'],sig(now['tape']),e]
        for z in restored:
            rt.a.start('Adapter')
            y=job(b,host,r,z['key'],z['side'])
            assert y['hp']==z['hp']and y['tape']==z['tape']and y['win']==z['win']
            seals.append([z['side'],z['key'],y['hp'],sig(y['tape'])])
        assert not host.identity()['denied']
    proof=dict(root=KEY,prices=prices,calls=calls,tickets=seals,recheck=len(plan['rows']))
    print(KEY,'full response',prices,[(k,v[0],v[2])for k,v in calls.items()],seals,flush=True)
    if record:save(W/'v4/audit/cold.gz',proof)
    return proof
if __name__=='__main__':restore(len(sys.argv)>1 and sys.argv[1]=='record')
