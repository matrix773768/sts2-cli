"""Cross-act feature isolation and deliberate invalid-binding tests on real menus."""
from copy import deepcopy
import gzip
import orjson
import torch
from rl_natural import JOB, read, open_pin, save, request_for
from rl_policy import ActorCritic, decide, features, prior, public_request


def main():
    folder=JOB/"panels/pilot"
    by_stratum={}
    plan=read(folder/"plan.json")
    ckpt=plan["spec"]["checkpoint"]
    model=ActorCritic().eval()
    model.load_state_dict(torch.load(open_pin(ckpt),weights_only=False)["model"])
    torch.set_num_threads(1)
    for seed in plan["seeds"]:
        item=read(folder/f"{seed}.receipt.json")
        world=orjson.loads(gzip.decompress(open_pin(item["file"]).read_bytes()))
        rows={r["step"]:r for r in world["world"]["rows"]}
        for r in world["model_requests"]:
            k=f'act{r["act"]}/{r["kind"]}'
            if r["reason"]!="sample" or k in by_stratum:
                continue
            raw=request_for(world["world"],rows[r["step"]])
            untouched=decide(model,raw,seed,ckpt["sha256"],"sample")
            extra=deepcopy(raw)
            extra.update(future_reward=99999,chosen_action=-1000,proof_rng="poison")
            extra["public"].update(instances="poison",native_counters="poison",boss="poison",region="poison")
            assert decide(model,extra,seed,ckpt["sha256"],"sample")==untouched
            s,o,b=features(public_request(raw))
            p=prior(len(o),b)[None]
            with torch.no_grad():
                _,v=model(s[None],o[None],p)
                _,other=model(s[None],(-o).flip(0)[None],p.flip(1))
            assert torch.equal(v,other)
            invalid=deepcopy(raw)
            invalid["legal"][r["base"]]="invalid_binding"
            try:
                decide(model,invalid,seed,ckpt["sha256"],"sample")
            except AssertionError:
                rejected=True
            else:
                raise AssertionError("corrupted native binding admitted")
            by_stratum[k]=dict(seed=seed,step=r["step"],excluded_fields_invariant=True,
                               critic_candidate_invariant=True,corrupted_binding_rejected=rejected)
        if len(by_stratum)==8:
            break
    assert len(by_stratum)==8
    save(JOB/"input-witness.json",dict(policy=ckpt,strata=by_stratum))


if __name__=="__main__":
    main()
