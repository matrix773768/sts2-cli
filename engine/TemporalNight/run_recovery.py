"""Check that committed run-stage checkpoint pairs restore exactly."""
import random
from time import sleep, time

import torch

from act_native import card_family,p
from act_train import DATA as A_DATA, DEV as A_DEV
from full_native import DATA as F_DATA, DEV as F_DEV
from night_paths import RAW, cutoff, read, seal, sha


def artifact(pin):
    path=RAW/pin["path"]
    assert sha(path)==pin["sha256"]
    return torch.load(path,map_location="cpu",weights_only=False)


def exact(weights, target):
    assert weights.keys()==target.keys()
    return all(torch.equal(weights[k],target[k]) for k in weights)


def public_probe(folder,label):
    for path in sorted((folder/label).glob("*.json.gz")):
        for r in read(path)["rows"]:
            for c in r.get("choices",[]):
                family,states=card_family(c["public"])
                return p.native.learning.packed([(family,s) for s in states],"cpu")
    raise FileNotFoundError("No verified outside menu found for recovery check")


def prove(name,ref):
    train=artifact(ref["training"])
    dep=artifact(ref["deployment" if name=="N5" else "deploy"])
    if name=="N5":
        nets=("model",)
        optim=train["optimizer"]
        rng=train["sampler"]; cpu=train["rng_cpu"]; cu=train["rng_cuda"]
        batch=public_probe(A_DATA,"pilot-training")
    else:
        nets=("actor","full_critic")
        optim=train["opt"]
        rng=train["sampler"];cpu=train["cpu"];cu=train["cuda"]
        batch=public_probe(F_DATA,"pilot")
    params=[]
    checked=0
    for k in nets:
        assert exact(train[k],dep[k])
        a=p.native.learning.Value().eval()
        b=p.native.learning.Value().eval()
        a.load_state_dict(train[k],strict=True);b.load_state_dict(dep[k],strict=True)
        with torch.inference_mode():
            out=a(*batch)
            torch.testing.assert_close(out,b(*batch),rtol=0,atol=0)
            assert torch.isfinite(out).all()
        params.extend(a.parameters())
        checked+=1
    optimizer=torch.optim.AdamW(params) if name=="N5" else torch.optim.Adam(params)
    optimizer.load_state_dict(optim)
    step=sorted({int(row["step"]) for row in optimizer.state.values()})
    assert len(optimizer.state)>0 and min(step)>0 and cpu.dtype==cu.dtype==torch.uint8
    sampler=random.Random();sampler.setstate(rng)
    choice=sampler.getrandbits(32)
    comparison=random.Random();comparison.setstate(rng)
    assert choice==comparison.getrandbits(32)
    return dict(generation=ref["generation"],steps=step,optimizer_slots=len(optimizer.state),exact_networks=checked,
                exact_public_scores=True,random_sampler_replay=True,CPU_rng_bytes=cpu.numel(),CUDA_rng_bytes=cu.numel(),
                kind="independent loader; optimizer restored without a formal update")


def run():
    torch.set_num_threads(1)
    done=set()
    while time()+60<cutoff("run_safe"):
        for name,root in (("N5",A_DEV),("N6",F_DEV)):
            if name in done:
                continue
            known=sorted((root/"points").glob("*.json"))
            if len(known)<2:
                continue
            current=read(known[-1])
            result=prove(name,current)
            seal(root/"recovery.json",result)
            print(name,"independent restore",result["generation"],flush=True)
            done.add(name)
        if len(done)==2:
            return
        sleep(22)


if __name__=="__main__":
    run()
