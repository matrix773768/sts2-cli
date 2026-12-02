"""Matched native autonomy. The common frozen Latest continues the fight past C."""
import shutil, time, re
from demand_config import *
from native_jobs import workers, fight, run, PACKED_EXE
from archive import record,unpack
from native_build import EXE
from measure import segment

def score(row,spec,job,tag):
    assert row["valid"] and row["script_hits"]==len(job.get("script",[]))
    begin=row["script_hits"];build=row["resources"]["build"];first=row["detail"][begin]
    if spec["panel"].startswith("historical"):
        assert first["key"]==spec["group"]["state"] and build==spec["group"]["build"]
    rec=unpack(record(spec["root"],"latest","demand-"+tag,job,row,"REP9D0"))
    ep=rec["episode"];ep["ordinary_labels"]=spec["root"]["room"]!="Boss"
    bi,end,horizon,before,z=segment(ep,rec["events"]["steps"],begin)
    goal=job["goal"];ss=ep["steps"][begin:end]
    for i,(st,seen) in enumerate(zip(ss,before,strict=True)):
        assert tuple(st["remaining"])==remaining(goal,*seen),(begin,i,st["remaining"],seen,goal)
    assert all("remaining" not in st for st in ep["steps"][end:])
    survive=z["resolution_hp"]>0 and (horizon=="C" or ep["status"]=="BattleVictory")
    alternatives=[]
    for i in z["prep_steps"]:
        st=ss[i]
        def kind(action):
            slot=re.search(r"hand_idx: (\d+)",action)
            if slot and action.startswith("PlayCard"):
                return ep["cards"][st["board"]["hand"][int(slot[1])]]["kind"]
            return action.split(" {")[0]
        if not st["action"].startswith("PlayCard"):continue
        others=[j for j,a in enumerate(st["menu"]) if kind(a)!=kind(st["action"])]
        if others:
            second=max(others,key=lambda j:st["logits"][j])
            alternatives.append(dict(step=begin+i,key=st["key"],card=kind(st["action"]),substitute=kind(st["menu"][second]),native=st["physical"][second][2]))
    return dict(world=job["seed"],root=spec["root"]["id"],build=build,panel=spec["panel"],tag=tag,goal=goal,
        prep_alternatives=alternatives,
        state=first["key"],menu=first["physical"],first_logits=first["logits"],first=first["native"],
        horizon=horizon,effects=z,alive=survive,strict=bool(survive and z["damage"]>=goal[0] and z["player_hit_loss"]<=goal[1]),
        early=bool(horizon=="terminal" and ep["status"]=="BattleVictory"),win=ep["status"]=="BattleVictory",
        path=[[st["key"],st["native"],st["action"],st["remaining"]] for st in ss],
        terminal_hp=ep["settled"][0]["hp"] if ep["status"]=="BattleVictory" else 0,
        all_potions=row["potions_used"],action_hash=ep["hash"])

def evaluate(panel,tag):
    start=time.monotonic();specs=gz(OUT/(panel+".json.gz"));tasks=[]
    for s in specs:
        j=s["job"]
        base=fight(s["root"],j["pct"],j["rng"],witness=True,effect_events=True)
        for goal in s["goals"]:
            tasks.append((s,dict(base,script=j.get("script",[]),goal=goal,use_head=tag!="A",neutral=tag=="B")))
    results=[]
    with workers(exe=EXE,scratch=OUT) as w:
        if tag!="A":
            for directory in w.dirs:shutil.copyfile(OUT/(tag+".json"),directory/"demand.json")
        for off in range(0,len(tasks),24):
            block=tasks[off:off+24]
            for (spec,j),r in zip(block,run(w,[j for _,j in block]),strict=True):
                results.append(score(r,spec,j,tag))
            if off%240==0:print(off,len(tasks),round(time.monotonic()-start),flush=True)
    zipout(OUT/(panel+"-"+tag+".json.gz"),results)
    print(tag,panel,len(results),sum(r["strict"] for r in results),flush=True)

def bypass():
    rows=gz(OUT/"natural.json.gz")[:16]
    jobs=[dict(s["job"],audit_menu=True) for s in rows]
    with workers(exe=PACKED_EXE,scratch=OUT) as w:ref=run(w,jobs)
    frames=sum(len(r["menus"]) for r in ref)
    with workers(exe=EXE,scratch=OUT) as w:
        for tag in "BC":
            for directory in w.dirs:shutil.copyfile(OUT/(tag+".json"),directory/"demand.json")
            test=run(w,[dict(j,use_head=True) for j in jobs])
            for a,b in zip(ref,test,strict=True):
                for key in ("menus","actions_hash","settled","status","reward"):assert a[key]==b[key]
    save(OUT/"bypass.json",dict(roots=len(rows),frames_per_arm=frames,arms=["B","C"],exact=True,fields=["logits","probabilities","values","physical menu","auxiliary outputs","action hash","settlement","reward"]))
if __name__=="__main__":
    if sys.argv[1]=="bypass":bypass()
    else:evaluate(*sys.argv[1:])
