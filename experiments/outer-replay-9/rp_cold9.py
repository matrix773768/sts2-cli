"""Device-independent check of the fitted models on the historical dev inputs."""
from rp_lock9 import *
from history9 import interactions9
from rp_native9 import engine

def exercise():
    gate(400000000)
    configure('cpu')
    gc.disable()
    g=fast(GROUPS);db=fast(PR/'problems.json.gz');d=fast(PR/'corpus.json.gz')
    seed=RULES['seeds'][0]
    assert not LOCK.exists() and not (JOB/'samples').exists()
    f=fast(fit_file(seed))
    check_fit(f,g['streams'][0],RULES['seeds'])
    ax=d['meta']['atlas']
    row=d['data']['dev']
    dev=build_data(db,row,ax,'cpu',False)
    nets=load_bundle(model_file(seed),MODELS9)
    observed={}
    for a,n in nets.items():
        assert fingerprint9(n)==f['best'][a]['hash']
        v=dev_metrics(a,n,dev,row,g['scale'])
        observed[a]=v['selected_hp']
    print(observed,flush=True)
    combos=interactions9({seed:model_file(seed)},ax,g['scale'])
    assert len(combos['interactions'])==216
    assert engine.TEST==TEST and engine.LOCK==LOCK and engine.JOB==JOB
    print(put5(DES/'first-reload.json',dict(dev=observed,seed=seed,fit=pin(fit_file(seed)),
        test_cases={k:len(v) for k,v in combos.items()})))
if __name__=='__main__':exercise()
