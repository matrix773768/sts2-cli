"""One observed menu only. The frozen decision is used for all 47 battles."""
from brief import *
from resume import stamp
def rule():return dict(rule8('r8all','own'),shadow=True,pilot=96)
def lock(tag):
    assert len(dev())==47
    stamp('LOCK-VARIANCE',dict(tag=tag,params=rule(),cases='all 47 DEV first T menus',method='VARIANCE.md',
        note='DEV only. Public re-deal for the rollout at hand changes. T verification unaffected.'),
        [DOC/'VARIANCE.md',OUT/f'build/{tag}/pin.json',OUT/'build/gshort/pin.json',OUT/'recheck/early.gz',OUT/'recheck/deep.gz',
         DOC/'SENS-POLICY-DEEP-SUMMARY.csv',DOC/'CENTRE-DEV-TOTAL.csv'])
def act(tag,n):
    start()
    lock=read(DOC/'LOCK-VARIANCE.json');assert lock['plan']['tag']==tag and lock['plan']['params']==rule()
    items=data('recheck/early.gz')['cases']
    assert len(items)==47
    with closing(port.Host(tag,math=False))as host,closing(Quick())as queue:
        for j,g in enumerate(items[:n]):
            safe(False)
            if now()>HAND:return
            r=g['r'];t=old('anchor/T',r);assert g['j']==j
            target=f'variance/{j}.gz'
            if (OUT/target).exists():
                obj=data(target);assert obj['bin']==binary(tag)and obj['cfg']['rule']==rule()
            else:
                root=port.base(r,host.probe)
                obj=bind(play_one,TAG=tag)(host,queue,r,root,rule())
                put(target,obj)
            y=obj['result']
            assert not validate(y,t)and y['tape']==t['tape']and y['settled']==t['settled']and y['proof']
            p=point(y,g['at']);assert strip(p)==g['prior']
            z=p.get('resource',{})
            assert len([h for *_,h in y['log']if 'resource'in h])<=1
            if z.get('indices'):
                assert z['original']==z['actual']==p['best']and z['committed']==g['paths'][0]
                assert len(z['indices'])==len(g['paths'])and sorted(z['indices'])==sorted(g['ix'])
            print(j,z.get('status'),len(z.get('indices',[])),round(y['whole']/1.e9,2),now(),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='lock':lock(sys.argv[2])
    else:act(sys.argv[1],int(sys.argv[2]))
