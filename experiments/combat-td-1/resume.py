"""Read-only resumption point. Never exposes an evaluation seed or runs a game."""
from night import *

def recover():
    fixed()
    training=JOB/'training'
    cold=read(training/'cold.json')
    assert cold==read(RES/'training.json')['cold']
    plan=read(open_pin(cold['plan']))
    assert plan['seeds']==list(SEEDS) and plan['use']==[SEEDS[0]]
    open_pin(plan['init']);open_pin(plan['inventory']);open_pin(plan['history'])
    assert plan['arms']=={'P1-MC':1.,'P1-TD':.7}
    for i,ref in zip(SEEDS,plan['paired'],strict=True):
        assert open_pin(ref).name==f'order-{i}.npz'
    checkpoints={}
    for role,x in cold['models'].items():
        selection=read(open_pin(x['selection']))
        curve=[read(open_pin(z)) for z in selection['rows']]
        assert [v['step'] for v in curve]==list(range(256,2561,256))
        best=min(curve,key=lambda v:(v['dev']['balanced_RMSE'],v['step']))
        assert best==selection['best'] and best['step']==x['step'] and x['ckpt']==best['ckpt']
        for v in curve:
            open_pin(v['ckpt']);open_pin(v['values'])
        checkpoints[role]=dict(step=x['step'],sha256=x['ckpt']['sha256'])
    guard=obj(open_pin(plan['worlds']))
    roles=guard['roles']
    used=set()
    for k,v in roles.items():
        assert len(set(v))==len(v) and not used.intersection(v),k
        used.update(v)
    deferred={k:dict(size=len(roles[k]),sha256=sig(roles[k])) for k in ('natural','diagnostic','reserved')}
    assert not LOCK.exists()
    return dict(head=HEAD,lock=cold['plan'],seed=SEEDS[0],checkpoints=checkpoints,
                separate_future_orders=plan['paired'][1:],unopened_domains=deferred,
                production=pin(X/'paired/allocation.json.gz'),original_confirmed=False,
                next_stage='new run ID and clock, original independent pilot, register dose before outcomes')
if __name__=='__main__':print(packed(recover()).decode())
