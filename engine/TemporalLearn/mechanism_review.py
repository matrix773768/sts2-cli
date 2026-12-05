"""Re-evaluate the five previously opened mechanism witnesses after selection."""
from math import ceil
from time import sleep,time

import torch
from study_paths import OUT, RAW, REVIEW, cutoff, read, save, sha
from checkpoints_v2 import deploy
from value_v2 import TemporalScorer
from public_v2 import encode_public
from battle_eval import execute

TOPICS={"VANTOM_BOSS":"墨影幻灵周期威胁","WATERFALL_GIANT_BOSS":"瀑布阶段及生存窗口",
        "TERROR_EEL_ELITE":"骇鳗尖叫时机","SKULKING_COLONY_ELITE":"珊瑚限伤及击杀窗口",
        "PHROG_PARASITE_ELITE":"异蛙资源及随机屏障"}


def describe(board):
    facts=[]
    for e in board["enemies"]:
        if e["hp"]<=0:continue
        d=dict(e["powers"]);intent=e["visible_intents"] or [e["intent"]]
        info=dict(kind=e["kind"],hp=e["hp"],intent=intent,attack=e["attack"])
        for name in ("HardenedShell","SteamEruption","Shriek","Slippery","Infested"):
            if name in d:info[name]=d[name]
        if d.get("HardenedShell",0)>0:
            info["attack_window_lower_bound"]=ceil(e["hp"]/d["HardenedShell"])
        if e["kind"]=='MonsterId("WaterfallGiant")':
            info["public_death_phase"]=e["max_hp"]==999999999 or "DeathBlow" in intent
        if d.get("Shriek"):
            info["distance_to_threshold"]=max(0,e["hp"]-d["Shriek"])
        facts.append(info)
    return facts


def run():
    torch.set_num_threads(1)
    path=OUT/"selection.json"
    while not path.exists():
        if time()+35>=cutoff("research_stop"):return
        sleep(4)
    target=read(path);step=target["step"]
    model=deploy(read(OUT/"points"/f"{step:05}.json"))
    scorer=TemporalScorer(model)
    archives={x["file"].split("/review/")[-1]:x["sha256"] for x in read(REVIEW/"archive.json")["workspace"]}
    cases=[]
    for f in sorted(REVIEW.glob("case-*/witness.json.gz")):
        ident=f.relative_to(REVIEW).as_posix()
        assert sha(f)==archives[ident]
        cases.append(read(f))
    assert len(cases)==5
    game=execute(step,"review","previously-opened",[x["entry"] for x in cases],model,5)
    if game is None:return
    raw=RAW/game["records"]["path"]
    assert sha(raw)==game["records"]["sha256"]
    matches=read(raw)
    summary=[]
    for case,match in zip(cases,matches,strict=True):
        meta=case["case"]
        assert [match["seed"],match["offset"]]==meta["key"]
        segments=[]
        for s in case["scenes"]:
            log=s["search"]; opts=log.get("options",[])
            s0=dict(archived_arm=s["arm"],step=s["step"],turn=log["turn"],options=len(opts),
                    deployable=log["has_reference"] and len(opts)>=2, blocked_by_rng=[
                        q for q in log["prefixes"] if "reveal_action" in q],
                    public=describe(s["board"]))
            if "scoring" in log:
                recorded=log["scoring"]
                choice, scores=scorer.score(dict(c_menu=opts,deck=recorded["deck"],score_only=not log["has_reference"]))
                top={a:i for a,i in recorded["choice"].items()}
                top["T0 v2"]=choice
                chosen={a:dict(index=i,actions=opts[i]["actions"],outcome_hp=opts[i]["end"]["hp"],
                               potions=opts[i]["end"].get("potions"),enemies=describe(opts[i]["end"]) if
                               not opts[i]["end"].get("terminal") else []) for a,i in top.items()}
                s0.update(choices=chosen,score={**recorded["values"],"T0 v2":scores})
            segments.append(s0)
        summary.append(dict(test=TOPICS[meta["enc"]], id=meta["case"],enc=meta["enc"], seed=meta["key"][0],
                            entry_HP=match["entry"],old_HP=meta["hp"][0],JB_HP=meta["hp"][1],
                            learned_HP=match["hp"],win=match["win"],potions=match["potions"],
                            verified=match["verified"],action_trace=match["actions"],menus=segments))
    save(OUT/"mechanism-review.json",dict(step=step,selection_qualified=target["qualified"],cases=summary,
        game=game,role="diagnostic only, no training or selection; original menus retain reference eligibility"))
    print("Archived five verified review fights",step,flush=True)

if __name__=="__main__":run()
