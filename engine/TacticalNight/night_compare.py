"""Compare checkpoints and generation ledgers without resampling or opening holdout worlds."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"TacticalLearning"))
from checkpoint import directory, read_checkpoint
from check import tensor_error
from policy import base


def compare(left, right, strict=False):
    folders=[directory(n) for n in (left,right)]
    pair=[read_checkpoint(d/"latest.pt") for d in folders]
    a,b=pair
    if a["ppo_steps"]!=b["ppo_steps"]:
        raise ValueError("different update budgets")
    rows=[[base.read(p) for p in sorted(d.glob("update-*.json"))] for d in folders]
    if [r["update"] for r in rows[0]]!=[r["update"] for r in rows[1]]:
        raise ValueError("different generation ranges")
    replay=[dict(step=x["update"],same_trajectory=x["rollout_sha256"]==y["rollout_sha256"],
                 adam_steps=[x["ppo"]["steps"],y["ppo"]["steps"]],epochs=[x["ppo"]["epochs"],y["ppo"]["epochs"]],
                 parity=[x["ppo"]["parity"],y["ppo"]["parity"]],kl=[x["ppo"]["metrics"]["kl"],y["ppo"]["metrics"]["kl"]])
            for x,y in zip(*rows)]
    state={k:a["state"][k]==b["state"][k] for k in ("rep7b_pacing","success","exposures","rep7b_course")}
    rng={k:tensor_error(a[k],b[k])==0 for k in ("aux_rng","rng","cuda_rng","cpu_rng")}
    error={k:tensor_error(a[k],b[k]) for k in ("model","ema","optimizer","sd")}
    result=dict(runs=[left,right],generations=replay,identical_ledger=state,identical_rng=rng,max_abs=error)
    if strict:
        assert all(state.values()) and all(rng.values())
        assert all(r["same_trajectory"] and max(r["parity"])<4e-5 and r["adam_steps"]==[12,12] for r in replay)
        assert rows[0][-1]["generation"]==rows[1][-1]["generation"]
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("left")
    p.add_argument("right")
    p.add_argument("--strict",action="store_true")
    a=p.parse_args()
    print(json.dumps(compare(a.left,a.right,a.strict),indent=2))
