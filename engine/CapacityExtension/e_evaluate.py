"""Historical development with an exclusively predeclared Hard selection rule."""
from argparse import ArgumentParser
from time import sleep,time

import torch

from e_paths import ARMS,OUT,RAW,SCHEDULE,WIDTH,cutoff,read,save,seal,sha,verify_asset
from model import architecture
import development as historical
import native_eval as native
from optimize import settings

BATTLE_STEPS=(8192,32768,65536,98304,131072)
SELECTION=[
    "Hard-only research rule: only common-dose completed development screens on 256 frozen Hard and 128 Ordinary.",
    "Candidate must have all planned Hard fights strictly independently verified and zero illegal native transitions.",
    "Prefer positive Hard paired HP relative to frozen J-B. Rank by Hard HP, rescued-minus-added deaths, earlier checkpoint.",
    "Ordinary is reported separately and never vetoes a Hard-specific point.",
    "If no positive qualified Hard point exists use a descriptive best or latest on missing screens.",
    "The room-routing representative is the single Hard-qualified arm with the largest development Hard HP score.",
    "Freeze all four weights and the representative before opening independent E outcomes."
]


def target_model(arm,pin):
    if arm not in ARMS:
        # The production J-B files retain the authenticated historical loader.
        net=architecture("W40")
        src=native.frozen_assets()[arm]
        assert src==pin
        obj=torch.load(verify_asset(pin),map_location="cpu",weights_only=arm!="J_B_2048")
        sd=obj["model"]
    else:
        obj=torch.load(verify_asset(pin),map_location="cpu",weights_only=True)
        ident=obj["identity"]
        assert (ident["study"],ident["role"],ident["arm"],ident["contract"]) == (
            "REP-17-CAPACITY-1E","CPU-FP32-score",arm,sha(OUT/"training-freeze.json"))
        net=architecture(WIDTH[arm])
        sd=obj["weights"]
    assert all(v.dtype==torch.float32 and torch.isfinite(v).all() for v in sd.values())
    net.load_state_dict(sd,strict=True)
    return net.eval()


def bind():
    native.OUT,native.RAW,native.ARM_ORDER,native.target_model=OUT,RAW,ARMS,target_model
    historical.OUT,historical.RAW,historical.ARM_ORDER,historical.POINTS,historical.BATTLE_POINTS=(
        OUT,RAW,ARMS,SCHEDULE,BATTLE_STEPS)
    historical.target_model=target_model

    def seal_rule(path,data):
        if path.name=="development-freeze.json":
            data=dict(data,selection=SELECTION)
        return seal(path,data)
    historical.seal=seal_rule


def select(n):
    chosen={}
    for arm in ARMS:
        scores={}
        for step in BATTLE_STEPS:
            f=OUT/"development-battle"/"screen"/f"{step:06}"/f"{arm}.json"
            if step<=n and f.is_file():
                obj=read(f)
                hard=obj["entries"]["Hard"]
                nat=obj["entries"]["Natural"]
                proof=hard["proof"]
                if proof["attempted"]==proof["verified"] and proof["stats"]["invalid"]==0:
                    base=hard["vs_JB"]["Hard"]
                    death=base["outcome"]
                    scores[step]=dict(HP=base["mean"],rescued=death.get("rescued",0),added=death.get("new_deaths",0),
                                      ordinary=nat["vs_JB"]["Ordinary"]["mean"])
        acceptable=[k for k,v in scores.items() if v["HP"]>0]
        def rank(k):
            v=scores[k]
            return v["HP"],v["rescued"]-v["added"],-k
        point=max(acceptable or list(scores),key=rank) if scores else n
        chosen[arm]=dict(step=point,latest=n,qualified_Hard=bool(acceptable),weight=native.checkpoint(arm,point),
                         selection_scores={str(i):x for i,x in scores.items()})
    qualified=[a for a,v in chosen.items() if v["qualified_Hard"]]
    route=max(qualified,key=lambda a:(chosen[a]["selection_scores"][str(chosen[a]["step"])]["HP"],a)) if qualified else None
    record=dict(shared=n,points=chosen,route_candidate=route,rule=sha(OUT/"development-freeze.json"),
                J_B=native.frozen_assets()["J_B_2048"])
    seal(OUT/"selection.json",record)
    save(OUT/"development-end.json",dict(selected=sha(OUT/"selection.json"),shared=n))
    print("CAPACITY-1E Hard selection",[(a,v["step"],v["qualified_Hard"]) for a,v in chosen.items()],route,flush=True)


def main(lanes):
    settings()
    bind()
    panels=historical.panels()
    packed,facts=historical.observations()
    from e_paths import PRIMARY
    seal(OUT/"development-source.json",dict(prior_prediction=sha(PRIMARY/"prediction-freeze.json"),
                            roles=["existing 191 Elite","existing 1024 TEMP-2B","fixed Hard256 and ordinary128"]))
    seen=set()
    while time()+150<cutoff("eval_stop"):
        common=[s for s in SCHEDULE if (OUT/"common"/f"{s:06}.json").is_file()]
        for s in (0,*common):
            if s in seen or not all((OUT/"points"/a/f"{s:06}.json").is_file() for a in ARMS):
                continue
            for a in ARMS:
                historical.predict(a,f"{s:06}",native.checkpoint(a,s),packed,facts)
            if s in BATTLE_STEPS:
                for a in ARMS:
                    if historical.battle_step(s,panels["screen"],lanes,a) is None:
                        return
            seen.add(s)
        if (OUT/"training-end.json").is_file() or (OUT/"training-incomplete.json").is_file() or time()>=cutoff("train_stop"):
            if common:
                select(max(common))
            return
        sleep(12)


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("--lanes",type=int,default=4)
    main(cli.parse_args().lanes)
