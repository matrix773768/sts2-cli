"""Validate model shape, CPU deployment anchors and checkpoint continuation metadata."""
import argparse

import numpy as np
import torch

from design import protocol
from fit import predict
from learn_paths import HARD,MODELS,OUT,PINS,ROOMS,pinned,read,save


def run(arm):
    from pipeline import p

    protocol()
    torch.set_num_threads(4)
    path=OUT/f"J-{arm}-curve.json"
    history=read(path)
    rows=history["checkpoints"]
    data=torch.load(MODELS/f"J-{arm}-encoded.pt",weights_only=False,map_location="cpu",mmap=True)
    net=p.wire.Score().model
    assert sum(x.numel() for x in net.parameters())==154673
    tick=rows[-1]["step"]
    zero=torch.load(pinned(rows[0]["checkpoint"]),weights_only=False,map_location="cpu")
    original=torch.load(pinned(PINS["value"]),weights_only=False,map_location="cpu")["model"]
    assert all(torch.equal(original[k],zero["model"][k]) for k in original)
    for item in rows:
        state=torch.load(pinned(item["checkpoint"]),weights_only=False,map_location="cpu")
        assert state["identity"]==history["identity"] and state["step"]==item["step"]
        assert state["model"].keys()==original.keys()
        assert all(state["model"][k].shape==original[k].shape for k in original)
        for room in ROOMS:
            marked=state["seen"][data["train"]["strata"]==room]
            c=item["coverage"][room]
            assert int(marked.sum())==c["unique"] and len(marked)==c["available"] and item["step"]*80==c["presentations"]
        rng=np.random.default_rng()
        rng.bit_generator.state=state["sampler"]
        categories=[np.flatnonzero(data["train"]["strata"]==room) for room in ROOMS]
        ticket=np.concatenate([rng.choice(ids,80,replace=True) for ids in categories])
        clone=np.random.default_rng()
        clone.bit_generator.state=state["sampler"]
        assert np.array_equal(ticket,np.concatenate([clone.choice(ids,80,replace=True) for ids in categories]))
        assert not state["step"] or state["optimizer"]["state"]
    held={k:data[k] for k in ("Hard","Natural")}
    expected={}
    pins={label:read(HARD/f"battle-{label}.json")["definition"]["weight"] for label in ("V16384","V65536")}
    for name,pin in {"old":PINS["value"],**pins}.items():
        net.load_state_dict(torch.load(pinned(pin),weights_only=False,map_location="cpu")["model"])
        expected[name]=predict(net,data["table"],held)
    calibration=expected["old"]
    for axis,ref in rows[0]["dev"].items():
        for room,x in ref.items():
            assert abs(x["rmse"]-calibration[axis][room]["rmse"])<1e-6
    score=p.value()
    score.model.load_state_dict(state["model"])
    assert score.values([dict(hp=0,terminal=True),dict(hp=42,terminal=True)],[])==[0.,42.]
    save(OUT/f"J-{arm}-gates.json",dict(parameters=154673,records=len(rows),last=tick,
          terminal_anchors=[0,42],fully_matching_initializer=True,optimizer_and_sampler=True,
          old_and_historical_predictions=expected))
    print("Accepted",arm,len(rows),"checkpoints",flush=True)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("arm",choices=("A","B"))
    run(ap.parse_args().arm)
