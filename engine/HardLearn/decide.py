"""Seal the decision to open a new independent panel using development data only."""
import argparse
from assess import fitpoints,select,stage_file
from learn_paths import OUT,read,seal


def extension(arm):
    p=fitpoints(arm)
    if not all(i in p for i in (2048,4096,8192)):
        answer=False
    else:
        all_rmse=all(p[8192]["dev"]["Hard"][r]["rmse"]<p[4096]["dev"]["Hard"][r]["rmse"] for r in ("Elite","Boss"))
        trial={r["step"]:r for r in select(arm,"A32")["screens"]}
        valid=all(i in trial for i in (2048,4096,8192))
        growing=valid and trial[4096]["mean"]-trial[2048]["mean"]>=.05 and trial[8192]["mean"]-trial[4096]["mean"]>=.05
        answer=bool(all_rmse and growing and trial[8192]["rescued"]>=trial[8192]["new_deaths"])
    save_path=OUT/f"extension-{arm}.json"
    seal(save_path,dict(arm=arm,qualifies=answer,checks="2048/4096/8192 Hard screening increase; both Hard RMSE decrease; death gate"))
    print("Extend",arm,answer,flush=True)


def confirm():
    observations=[]
    qualified=[]
    for arm,budget in (("A","A32"),("B","A32"),("B","O96")):
        found=OUT/f"preselect-{arm}-{budget}.json"
        if not found.exists():
            continue
        point=read(found)
        name=f"J-{arm}-{point['step']}-{budget}"
        files=[stage_file(stage,name+"-metrics") for stage in ("dev-Hard","dev-Natural")]
        if not all(p.exists() for p in files):
            continue
        hard=read(files[0])["metrics"]["Hard"]
        ordinary=read(files[1])["metrics"]["Ordinary"]
        o=hard["outcome"]
        checks=dict(eligible_checkpoint=(not point["descriptive_only"] or budget=="O96") and point["step"]>0,
                    hard_gain=hard["mean"]>=.25,hard_lower=hard["ci95"][0]>0,
                    death=o["rescued"]>=o["new_deaths"],ordinary=ordinary["mean"]>=-.25,
                    complete=not hard["pending"] and not ordinary["pending"])
        passed=all(checks.values())
        row=dict(name=name,selection=point,hard=hard,ordinary=ordinary,checks=checks,passes=passed)
        observations.append(row)
        if passed:
            qualified.append(dict(name=name,arm=arm,step=point["step"],budget=budget,weight=point["checkpoint"]))
    seal(OUT/"confirmation-admission.json",dict(observations=observations,qualified=qualified,
         criterion="Hard >= +0.25 HP, 95% lower > 0, rescued >= newly dead, Natural ordinary >= -0.25; all paired",
         stopped_when_empty=True))
    print("Confirmation admission",[(x["name"],x["passes"]) for x in observations],flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=("extend","confirm"))
    p.add_argument("arm",nargs="?",choices=("A","B"))
    a=p.parse_args()
    extension(a.arm) if a.action=="extend" else confirm()
