"""Cold rebuild and real mode changes on one host. No role in model selection."""
from play7 import *
from verify_f6 import business
def run():
    x,y=H/'build/quick1',H/'clean/cold7'
    for k in (x,y):
        p=get(k/'pin.json')
        assert digest(k/'input.json')==p['input'] and digest(k/'f5.exe')==p['sha']
        assert all(digest(k/'src'/n)==d for n,d in get(k/'input.json')['inputs'].items())
    assert get(x/'input.json')['inputs']==get(y/'input.json')['inputs']
    assert get(x/'extra.json')==get(y/'extra.json')
    assert all(digest(X/f)==h for f,h in get(x/'extra.json')['inline'].items())
    cases=panel('f6compat');oldN=panel('f6locked')
    warm=panel('scout')
    stages=[('compat','C',cases),('frozen','N',oldN),('fast','Pack_384_control_U_0_0_6',warm),
            ('other','Pack_384_control_K_full_310_2_1_cross_0',warm),('back','C',cases[:8])]
    opts={m:version(m)for _,m,_ in stages}
    pulse('coldreturn',True)
    with closing(launch('cold7'))as e:
        for stage,m,items in stages:
            for r,b in items:
                p=W/'restage'/stage/(r['id']+'.gz')
                run1(e,r,b,m,opts[m],p)
            print(stage,m,len(items),flush=True);pulse('shift')
        log(H/'jobs/return.json',dict(identity=e.identity(),cfg=opts,clock=pulse('returncold')))
    # Compare against already frozen histories in a fresh process outside the fence.
def check():
    rows=[];counts=Counter()
    targets=[('compat','C',panel('f6compat')),('frozen','N',panel('f6locked')),('back','C',panel('f6compat')[:8])]
    for key,mode,cases in targets:
        for r,b in cases:
            path=r['id']+'.gz'
            sample=get(W/'restage'/key/path)
            assert sample['mode']==mode and sample['b']==b
            if mode=='C':
                x=get(W5/'paired/c'/path)
                assert not compare.first(x,sample)
            else:
                x=get(W6/'test/N'/path)
                assert business(x)==business(sample)
            w=sample['result']['world'];a=w['search_log']
            changes=sum(bool(row.get('f6',{}).get('pick'))for row in a)
            counts[key+'Roots']+=len(a);counts[key+'Changes']+=changes
            rows.append(dict(stage=key,mode=mode,id=r['id'],n=len(a),changes=changes,moves=w['steps'],
                 hp=w['settled'][0]['hp'],tape=sig(w['tape'])))
    assert counts['compatRoots']==290 and counts['frozenChanges']==13 and counts['frozenRoots']==487
    table('RETURN',rows)
    print(counts)
if __name__=='__main__':run()if sys.argv[1]=='run'else check()
