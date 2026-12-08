"""Independent new-panel comparison at a common dose across the three Hard inventories."""
import torch

from e_paths import ARMS,FIRST,OUT,read,save,seal,sha,verify_asset
from e_confirm import ordered_raw,roots
from e_evaluate import bind,target_model
from native_eval import checkpoint,evaluate,frozen_assets
from confirmation import matched_native,world_ci
from model import architecture
from optimize import settings
import native_eval as native


def main():
    settings()
    bind()
    dose=min(read(run/"training-end.json")["common"] for run in (OUT,FIRST))
    seal(OUT/"confirmation-lock.json",dict(
        prior_selection=sha(FIRST/"selection.json"),new_training=sha(OUT/"training-freeze.json"),
        shared=dose,cohort="1024 independent balanced Hard encounters",
        widths=["A256-A40","B256-B40","L256-L40"],
        contrasts=["(L256-L40)-(B256-B40)","(L256-L40)-(A256-A40)"]))
    names=("A40","A256","B40","B256")
    prior={a:read(FIRST/"points"/a/f"{dose:06}.json")["deployment"] for a in names}
    separate={a:checkpoint(a,dose) for a in ARMS}
    native.target_model=lambda a,p: prior_model(a,p) if a in names else target_model(a,p)
    panel=roots("hard",1024,4)
    if panel is None:
        return
    outcomes={}
    for a,pin in {**prior,**separate,"J_B_2048":frozen_assets()["J_B_2048"]}.items():
        item=evaluate("independent-scale","Hard",panel,a,pin,4)
        if item is None:
            return
        outcomes[a]=item
    differences={f"{tier}256-{tier}40":matched_native(outcomes[f"{tier}256"],outcomes[f"{tier}40"],hard=True)
                 for tier in ("A","B","L")}
    indexed={a:ordered_raw(outcomes[a]) for a in (*names,*ARMS)}
    keys=sorted(set.intersection(*(set(rows) for rows in indexed.values())))
    interactions={}
    for tier in ("A","B"):
        deltas=[]
        for k in keys:
            wide,narrow,other_wide,other_narrow=(indexed[a][k] for a in ("L256","L40",tier+"256",tier+"40"))
            assert len({(x["room"],x["entry"],x["enc"]) for x in (wide,narrow,other_wide,other_narrow)})==1
            difference=(wide["hp"]-narrow["hp"])-(other_wide["hp"]-other_narrow["hp"])
            deltas.append((k[0],wide["room"],difference))
        interactions[f"large-minus-{tier}"]=world_ci(deltas)
    save(OUT/"large-confirmation.json",dict(dose=dose,comparisons=differences,proofs=outcomes,
        interactions=interactions,all_paired=len(keys),
        vs_JB={a:matched_native(v,outcomes["J_B_2048"],hard=True) for a,v in outcomes.items() if a!="J_B_2048"}))


def prior_model(arm,pin):
    obj=torch.load(verify_asset(pin),map_location="cpu",weights_only=True)
    identity=obj["identity"]
    assert (identity["study"],identity["role"],identity["arm"],identity["contract"])==(
        "REP-17-CAPACITY-1E","CPU-FP32-score",arm,sha(FIRST/"training-freeze.json"))
    model=architecture("W256" if arm.endswith("256") else "W40")
    model.load_state_dict(obj["weights"],strict=True)
    return model.eval()


if __name__=="__main__":
    main()
