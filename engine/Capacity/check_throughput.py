"""Exact tensor parity against the frozen collator, GAE boundaries and operator timings."""
import pickle
from unittest.mock import patch
from torch.profiler import profile, ProfilerActivity, record_function
from throughput import OUT, SCRATCH, WORK, FORMS, batch, model, prior
import json
import numpy as np
import torch
from verify_capacity import load_data
from learner import update
from packed import Corpus, typed
from capacity import base, Policy


def tensor_checks():
    _,records=load_data()
    results={}
    for mode in ("A2","B2","C+2"):
        packed=Corpus(typed(records,FORMS,mode!="A2"),mode)
        perm=torch.randperm(len(records),generator=torch.Generator().manual_seed(9))
        for ids in perm.split(31):
            expected=batch([records[i] for i in ids],mode,FORMS)
            actual=packed.select(ids)
            assert actual.keys()==expected.keys()
            for k,v in expected.items():
                if isinstance(v,torch.Tensor):
                    assert torch.equal(actual[k],v),(mode,k)
                else: assert actual[k]==v
        results[mode]=len(records)
    # Outside -> combat -> outside -> terminal combat, including act-3 stage 3.
    for bonus in (0.,.05):
        rewards=[.002,bonus,.002,1.]
        values=[.1,.2,.3,.4]
        ep=[];tail=nxt=0.
        for i in reversed(range(4)):
            tail=rewards[i]+nxt-values[i]+.97*tail
            ep.insert(0,[(prior.COMBAT if i%2 else -1,),None,None,0,0,0,values[i],rewards[i],tail])
            nxt=values[i]
        prior.outside_gae(ep)
        np.testing.assert_allclose([x[8] for x in ep],[.002+bonus+.3-.1+.97*(1.002-.3),
             bonus+.3-.2+.97*(.002+.4-.3+.97*.6),1.002-.3,.6])
    prior.save(OUT/"tensor-checks.json",dict(records=results,gae_boundaries=2))


def operator_profile(mode):
    db=json.loads((WORK/"dataset.json").read_bytes())
    with (SCRATCH/("fixture-"+mode)/"fixed.pkl").open("rb") as f:
        data,state=pickle.load(f)
    net=model(mode,db)
    opt=torch.optim.Adam(net.parameters(),lr=.002)
    torch.set_rng_state(state)
    import sys
    from contextlib import ExitStack
    def wrapped(name,fn):
        def call(*a,**kw):
            label=name
            if name=="rep/aggregate":
                label+="/"+sys._getframe(1).f_code.co_name
            with record_function(label): return fn(*a,**kw)
        return call
    with profile(activities=[ProfilerActivity.CPU]) as prof, ExitStack() as stack:
        for obj,attr in [(base,"aggregate"),(base,"normalized"),(Policy,"interact"),(Policy,"static"),
                         (torch,"unique"),(net.source,"forward"),(net.target,"forward")]:
            label=("role" if obj in (net.source,net.target) else attr)
            stack.enter_context(patch.object(obj,attr,wrapped("rep/"+label,getattr(obj,attr))))
        update(net,opt,data,64)
    events=prof.key_averages()
    prior.save(OUT/("operators-"+mode+".json"),{ev.key:[ev.count,ev.self_cpu_time_total,ev.cpu_time_total] for ev in events})

if __name__=="__main__":
    prior.pin(prior.cores()[0]);torch.set_num_threads(1)
    tensor_checks()
    for mode in ("B2","C+2"):operator_profile(mode)
