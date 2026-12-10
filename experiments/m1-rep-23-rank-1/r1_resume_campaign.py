"""Continue the original campaign after the audited interrupted production window."""
from datetime import datetime
from time import sleep

import r1_campaign as campaign
from r1_entry import ROOT, clock, pin, read
from r1_progress import run_inventory
from r1_recovery import DIRECTORY, MISSING, accepted


def main():
    global_state=ROOT/"resume-state.json"
    assert not global_state.exists()
    campaign.STATE=global_state
    bounds=clock()
    assert bounds["budget_seconds"]==11607
    campaign.HARD=datetime.fromisoformat(bounds["hard"])
    stage=campaign.run_stage
    snapshot=campaign.snapshot
    left=campaign.seconds_left
    plan=pin(ROOT/"plan-v1/plan.json")
    assert len(accepted(ROOT/DIRECTORY,plan))==704
    assert all(read(ROOT/r/"result.json")["passed"] for r in ("gradient-v2","identity-v1"))
    cohort="production-round3-resumed-v1"
    original=["pilot-v2","production-v1","production-round2-v1"]
    snapshot("awaiting_primary", current=cohort, recoverable=704, remaining=len(MISSING))
    end=datetime.fromisoformat(bounds["production_end"])
    while not any((ROOT/cohort/"jobs").glob("*.json")):
        if left(end)<0:
            raise TimeoutError("Third-round completion did not publish its job receipt")
        sleep(8)
    third=run_inventory(cohort)
    assert third["active_after"] and not any(third["active_after"])
    cfg=read(ROOT/cohort/"config.json")
    assert cfg["selected"]==[dict(role="train3",index=i) for i in MISSING]
    campaign.STAGES.append(dict(id=cohort,status="drained",stats=third))
    prior=[*original,DIRECTORY,cohort]
    if third["menus"].get("train3/True",0)!=len(MISSING) and left(end)>240:
        job="production-round3-reserves-v1"
        stage(job,"r1_native","plan-v1","train3","--workers",12,"--prior",DIRECTORY,cohort,
              minutes=min(9.,left(end)/60),boundary="production_end",allow_incomplete=True)
        prior.append(job)
    dev=stage("dev-packed-v1","r1_pack","plan-v1","dev","production-v1",minutes=9.)
    train=stage("train-packed-v1","r1_pack","plan-v1","train",*prior,minutes=16.)
    assert train["valid"]==1022 and dev["valid"]==48
    fit=stage("weights-v1","r1_model","train-packed-v1","--dev","dev-packed-v1","--steps",4096,
              minutes=28.,boundary="fit_latest",gpu=True)
    assert fit["frozen"]
    stage("dev-eval-v1","r1_eval","weights-v1","dev-packed-v1",minutes=10.)
    cutoff=datetime.fromisoformat(bounds["confirm_end"])
    stage("confirm-v1","r1_native","plan-v1","confirm","--workers",12,"--seal","weights-v1",
          minutes=max(1.,left(cutoff)/60-4),boundary="confirm_end",allow_incomplete=True)
    confirmation=run_inventory("confirm-v1")
    names=["confirm-v1"]
    if confirmation["menus"].get("confirm/True",0)<64 and left(cutoff)>5*60:
        stage("confirm-reserves-v1","r1_native","plan-v1","confirm","--workers",12,
              "--seal","weights-v1","--reserves","--prior","confirm-v1",
              minutes=max(1.,left(cutoff)/60-2),boundary="confirm_end",allow_incomplete=True)
        names.append("confirm-reserves-v1")
    if confirmation["menus"].get("confirm/True",0) or len(names)>1:
        stage("confirm-packed-v1","r1_pack","plan-v1","confirm",*names,minutes=9.)
        result=stage("confirm-eval-v1","r1_eval","weights-v1","confirm-packed-v1",minutes=10.)
    else:
        snapshot("unresolved_confirmation",current=None,reason="no complete confirmation menu")
        return
    if result["admission"]!="eligible":
        snapshot("research_complete",current=None,natural="not_launched",reason=result["admission"])
        return
    if left(campaign.HARD)<13*60:
        snapshot("research_complete",current=None,natural="not_launched",reason="time_left_for_safe_archive")
        return
    smoke=stage("smoke-v1","r1_play","smoke","wire-v1","--weights","weights-v1","--workers",4,
                minutes=5.,allow_incomplete=True)
    if not smoke or not smoke["passed"]:
        snapshot("research_complete",current=None,natural="not_launched",reason="engineering_smoke")
        return
    play=stage("natural-v1","r1_play","natural","wire-v1","--weights","weights-v1",
               "--evaluation","confirm-eval-v1","--smoke","smoke-v1","--workers",12,
               minutes=max(1.,left(campaign.HARD)/60-9),allow_incomplete=True)
    if play is None and left(campaign.HARD)>5*60:
        play=stage("natural-recovered-v1","r1_play","recover","natural-v1",minutes=3.,allow_incomplete=True)
    snapshot("research_complete",current=None,natural="finished" if play and play["completed"]==512 else "partial")


if __name__=="__main__":
    try:
        main()
    except Exception as error:
        campaign.snapshot("with_unresolved_stage",error=repr(error))
        raise
