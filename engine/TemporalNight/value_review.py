"""Normal development failures and historical cases, isolated from model selection."""
from collections import Counter
from time import sleep, time

import torch

from night_paths import OUT, RAW, arm_directory, cutoff, historical, read, save, seal, sha
from value_eval import LegacyScorer, TemporalScorer, native
from value_train import ARMS, deploy
from panel_contract import panels
from pipeline import Lane, Native, p
import pipeline


def old_cases():
    frozen=read(historical.REVIEW/"archive.json")
    manifest={x["file"].split("/review/")[-1]:x["sha256"] for x in frozen["workspace"]}
    cases=[]
    for path in sorted(historical.REVIEW.glob("case-*/witness.json.gz")):
        assert sha(path)==manifest[path.relative_to(historical.REVIEW).as_posix()]
        cases.append(read(path))
    assert len(cases)==5
    return cases


def scores(models,cases):
    cks={}
    for a,model,family in models:
        scorer=(LegacyScorer if family=="B" else TemporalScorer)(model)
        rows=[]
        for case in cases:
            rec=[]
            for scene in case["scenes"]:
                query=scene["search"]
                row=dict(step=scene["step"],turn=query["turn"],reference=query["has_reference"],options=query["count"],
                         reveal_count=sum("reveal_action" in j for j in query["prefixes"]))
                if "scoring" in query:
                    deck=query["scoring"]["deck"]
                    opts=query["options"]
                    chosen,values=scorer.score(dict(c_menu=opts,deck=deck),Counter())
                    row.update(saved=query["scoring"]["values"],choice=chosen,chosen_actions=opts[chosen]["actions"],
                               scores=values,in_deployment=bool(query["has_reference"]))
                rec.append(row)
            rows.append(dict(case=case["case"],queries=rec))
        cks[a]=rows
    return cks


def failed_cases(arm,point,model,architecture):
    full=read(arm_directory(arm)/"battle-full.json")
    info=full["panels"]["Hard"]["records"]
    src=RAW/"value"/arm/info["path"]
    assert sha(src)==info["sha256"]
    ranked=read(src)
    other,_=native.baseline("Hard","JB")
    entries={(x["job"]["seed"],len(x["job"]["prefix"])):x for x in panels()["full"]["Hard"]}
    ordered=sorted((x for x in ranked if x["room"]=="Boss" and not x["win"]),
                   key=lambda x:(not other[(x["seed"],x["offset"])]["win"],
                                 -other[(x["seed"],x["offset"])]["hp"],x["seed"],x["offset"]))
    cases=[];kinds=set()
    for row in ordered:
        if row["enc"] not in kinds:
            kinds.add(row["enc"]);cases.append(row)
        if len(cases)==5:
            break
    if not cases:
        return []
    from battle import force_replay, result
    folder=RAW/"value/review"
    folder.mkdir(parents=True,exist_ok=True)
    pipeline.RAW=p.native.LOG=p.wire.LOG=folder
    lane=Lane("O96","compact")
    worker=Native(lane.exe,True)
    docs=[]
    scorer=(LegacyScorer if architecture=="B" else TemporalScorer)(model)
    jb_state=torch.load(historical.pinned(read(historical.LEARN/"dev-Hard-J-B-2048-O96.json")["identity"]["weight"]),
                        map_location="cpu",weights_only=False)["model"]
    jb=Lane("O96","compact")
    jb.sc.model.load_state_dict(jb_state,strict=True)
    try:
        for row in cases:
            e=entries[(row["seed"],row["offset"])]
            job=dict(e["job"],search=True,open=True,transition_limit=96)
            shared=[]
            def judge(q):
                choice,learned=scorer.score(q,Counter())
                lane.clock=Counter()
                lane.shapes=Counter()
                jb.clock=Counter()
                jb.shapes=Counter()
                old_pick,old=lane.score(q)
                jb_pick,j=jb.score(q)
                plans=[dict(actions=o["actions"],end=o["end"],original_ref=o["reference"]) for o in q["c_menu"]]
                shared.append(dict(old=old,jb=j,learned=learned,old_choice=old_pick,jb_choice=jb_pick,pick=choice,
                                   score_only=q.get("score_only"),plans=plans))
                return choice,learned
            w,_,_=worker.run(job,judge,lane.outer,Counter())
            a,=force_replay(p,historical.pinned(historical.PINS["greedy"]),[job],[w])
            assert a["hash"]==w["hash"]
            case=result(e,w,a,{})
            assert (case["hp"],case["actions"])==(row["hp"],row["actions"])
            logs=w["search_log"]
            scores_iter=iter(shared)
            menus=[]
            for q in logs:
                qscore=next(scores_iter) if "chosen" in q or "score_only" in q else None
                menus.append(dict(step=q["step"],turn=q["turn"],count=q["count"],reference=q["has_reference"],
                                  random=[r for r in q["prefixes"] if "reveal_action" in r],stats=q["stats"],
                                  scoring=qscore))
            assert next(scores_iter,None) is None
            ref=other[(row["seed"],row["offset"])]
            summary=dict(id=[row["seed"],row["offset"]],enc=row["enc"],HP=[case["hp"],ref["hp"]],verified=True,
                         candidates=sum(q["count"] for q in menus),
                         no_reference=sum(not q["reference"] for q in menus),
                         random_barriers=sum(not q["reference"] and bool(q["random"]) for q in menus),
                         ranked_differently=sum(q["scoring"] is not None and q["reference"] and
                                                q["scoring"]["pick"]!=q["scoring"]["jb_choice"] for q in menus))
            path=folder/f'{arm}-{row["seed"]}-{row["offset"]}.json.gz'
            save(path,dict(case=case,reference=ref,menus=menus,entry=e,verified=True))
            docs.append(dict(summary,raw=dict(path=path.relative_to(RAW).as_posix(),sha256=sha(path))))
    finally:
        worker.close()
    return docs


def run():
    torch.set_num_threads(1)
    seal(OUT/"value/review-plan.json",dict(new_boss="five distinct verified deaths; J-B survival first; highest J-B HP then seed",
           historical="five named 12J already opened cases, no training and no selection",
           interpretation="menu eligibility and deterministic preferences only; no outcome for absent candidates"))
    while time()+120<cutoff("value_safe"):
        if (arm_directory("N4")/"battle-full.json").exists() or (OUT/"value/N4-skipped.json").exists():
            break
        sleep(20)
    models=[]
    points={}
    for arm in (*ARMS,"N4"):
        folder=arm_directory(arm)
        if not (folder/"battle-full.json").exists():
            continue
        at=read(folder/"battle-full.json")["step"]
        point=read(folder/"points"/f"{at:05}.json")
        points[arm]=point
        models.append((arm,*deploy(arm,point)))
    if not models:
        return
    historical_cases=scores(models,old_cases())
    rank=lambda x:read(arm_directory(x[0])/"battle-full.json")["panels"]["Hard"]["compared"]["JB"]["Hard"]["mean"]
    a,m,f=max(models,key=rank)
    newest=failed_cases(a,points[a],m,f) if time()+150<cutoff("value_safe") else []
    save(OUT/"value/review.json",dict(historical=historical_cases,new_boss=newest,new_boss_arm=a))
    print("Historical and new Boss diagnostics",len(newest),flush=True)


if __name__=="__main__":
    run()
