"""Consume only the frozen RP9 decision set. Use RP8's audited native collector and proof reader."""
from domain9 import *
from rp_plan9 import *
import rp_batch8 as engine
from rp_stream8 import follow,init8
from rp_audit8 import AUDIT
from rp_query8 import find,ST8,request
from rp_batch8 import donefile,paths,config8
import time

def guard_panel(names):
    gate(2500000000)
    assert names and all(g in PHASES9 for g in names) and len(set(names))==len(names)
    authorized=fast(LOCK)
    assert authorized['blind']==pin(TEST) and authorized['keys']==pin(DES/'keys.json.gz')
    assert authorized['plan']==pin(PLAN) and authorized['groups']==pin(GROUPS)
    assert read(PLAN)['rules']==RULES and not authorized['reduced']
    assert len(authorized['fits'])==len(RULES['seeds'])
    for fit in authorized['fits']:
        f=fast(open_pin(fit))
        open_pin(f['model'])
    panel=fast(TEST)
    assert panel['units']==make_tasks(panel['db'],read(PLAN)['order']['held'])
    expected=panel['units']['primary']
    for z in authorized['predictions']:
        assert len(expected)==len(z['rows'])
        for r,t in zip(z['rows'],expected,strict=True):
            assert all(r[k]==t[k] for k in ('id','enemy','moves'))
    for k,u in panel['db'].items():
        assert sig(u)==authorized['inputs'][k]
        assert u=={x:v for x,v in find(k).items() if x!='public'}
    # This only points to the 24 previously accepted entry tests. All writes
    # go through the new JOB, except that the pinned native binaries are read in place.
    engine.ENG=EIGHTH/'engineering'
    control=fast(engine.ENG/'accepted.json')
    assert control['backend']==pin(EIGHTH/ST8/'backend.json')
    assert read(JOB/ST8/'backend.json')==read(EIGHTH/ST8/'backend.json')
    assert engine.LOCK==LOCK and engine.TEST==TEST and engine.DATA==JOB/'samples'
    assert len(control['rows'])==24 and engine.JOB==JOB
    print('prediction lock',sha(LOCK),'panels',names,flush=True)

def run(mode,workers,names):
    guard_panel(names)
    if mode=='collect':
        with ProcessPoolExecutor(workers) as pool:
            for name in names:
                complete=engine.run_phase(name,pool,workers,CUTOFF)
                if not complete:break
                d=fast(donefile(name))
                assert d['complete'] and d['panel']==pin(LOCK)
    elif mode=='audit':
        with ProcessPoolExecutor(workers,initializer=init8) as pool:
            for name in names:
                if not follow(name,workers,pool,(DRAIN-timedelta(minutes=2)).timestamp()):break
                assert fast(AUDIT/(name+'.json.gz'))['lock']==pin(donefile(name))
    else:raise ValueError(mode)

if __name__=='__main__':
    run(sys.argv[1],int(sys.argv[2]),sys.argv[3:])
