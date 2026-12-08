"""Counterfactual phase timing at the waterfall and the Vantom attack deadline."""
from review_paths import OUT,RAW,read,receipt,save,seal,verify_asset
from classic import JB,ROUTE,conditions,configure,entries,models
from conditional import OldCRuntimes,setup
from native_eval import frozen_assets
from supplement import by_turn,manual


def work(cases):
    see={c["case"]["case"]:c for c in cases}
    runtime=OldCRuntimes(frozen_assets())
    tasks=[]
    try:
        root,board,_=by_turn(see["02"],JB,10)
        root["id"]+="-phase"
        public,menu,_=setup(runtime,root)
        assert public["board"]==board["board"]
        transformed=menu["options"][menu["chosen"]]
        immediate=dict(id="transform",family="D96",path=transformed["actions"],endpoint=transformed["end"],
                       reasons=["historical R10 active phase change"])
        blocked=next(x for x in menu["prefixes"] if not x["prefix"] and x["binding"]["kind"]=="end_turn")
        pass_turn=dict(id="pass",family="EndTurn",path=[blocked["reveal_action"]],endpoint=None,
                       reasons=[blocked["event"],"random next intent after preserving normal phase"])
        guard=manual(runtime,root,board,("FlameBarrierCard","DefendIronclad"),"defend and defer")
        assert not any(e["intent"]=="DeathBlow" for e in guard["endpoint"]["enemies"] if e["hp"]>0)
        guard.update(id="guard",family="EndTurn",physical_only_endpoint=guard["endpoint"],endpoint=None)
        tasks.append(dict(root=root,public=public,options=[immediate,pass_turn,guard],
                          case="02",scene="R10 phase/reveal",deployable=False))
        root,board,_=by_turn(see["01"],JB,9)
        root["id"]+="-deadline"
        public,_,_=setup(runtime,root)
        a=manual(runtime,root,board,("Bash","Hemokinesis"),"vulnerability and Hemokinesis")
        a["id"]="vulnerable"
        b=manual(runtime,root,board,("TwinStrike","Hemokinesis","StrikeIronclad"),"three attacks")
        b["id"]="three"
        tasks.append(dict(root=root,public=public,options=[a,b],case="01",scene="R9 deadline",
                          deployable=False))
    finally:
        runtime.close()
    file=RAW/"phase-plan.json.gz"
    save(file,tasks)
    seal(OUT/"phase-plan.json",dict(raw=receipt(file),purpose="different independent paired sample keys, fixed before both continuation panels",
         scope="random reveal routes stratified separately from complete C; observed menu did not offer a complete delay at waterfall R10"))
    return tasks


if __name__=="__main__":
    configure()
    nets,_=models()
    p=OUT/"phase-plan.json"
    tasks=read(verify_asset(read(p)["raw"])) if p.exists() else work(entries())
    dose=read(OUT/"conditional-allocation.json")["dose_per_batch"]
    conditions(tasks,dose,"phase-old-C")
    conditions(tasks,dose,"phase-B40",nets[ROUTE][0])
