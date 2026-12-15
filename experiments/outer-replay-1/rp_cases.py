"""A few legal same-parent cases to interpret the late jump. No edit to a deck."""
from cradle import *
from rp_run import *
from rp_marks import label
from rp_pursue import OLD,HOT,SEED,Draft
from rp_assay import measure


def scenarios():
    # The original five Orrery menus, then a real shop choice and rest.
    # Each replacement keeps card count constant. Never interpret specific
    # alternative cards as the pure effect of absence.
    return {
        "armor":[0,3,1,3,2,5,-1],
        "cruelty":[0,3,0,3,0,5,-1],
        "both":[0,3,1,3,0,5,-1],
        "taunt":[0,3,2,3,0,5,-1],
        "leave":[0,3,0,3,2,8,-1],
    }


def probe(tag):
    check()
    verify_backend()
    h=JOB/"cases"/tag
    h.mkdir(exist_ok=False,parents=True)
    anchor=read(HOT)
    known=read(JOB/"confirm/first/cold.json.gz")
    plan=put(h/"plan.json",dict(scenarios=scenarios(),anchor=pin(HOT),keys=pin(JOB/"pairs/hot/summary.json"),
                               code=sha(HERE/"rp_cases.py")))
    lab=ReplayLab(VERSION,h/"runtime")
    start=lab.cpu()
    result=[]
    try:
        for name,p in scenarios().items():
            policy=Draft(anchor["world"],p)
            r=protected_play(lab,SEED,"H",policy)
            assert r["verified"] and r["status"] in ("Death","Victory")
            link=put(h/(name+".json.gz"),r)
            w=r["world"]
            marks=label(r)
            s=next(x for x in w["rows"] if x["step"]==marks[0]["step"]-1)
            state=s["ov_pre"]
            assert len(state["deck"])==36 and state["hp"]==78 and state["max"]==83
            assert state["potions"]==([] if name=="leave" else ["BlockPotion"])
            record=dict(name=name,ref=link,marks=marks,stats=outcome(r),cards=[c["kind"] for c in state["deck"][-3:]],probes=[])
            for m in label(known):
                for i in range(8):
                    item=measure(lab,SEED,w,s,m["enemy"],i,"rp1-hot",stage=m["boss"])
                    f=put(h/f'{name}-{m["boss"]}-{i}.json.gz',item)
                    record["probes"].append(dict(ref=f,label=item["label"]))
            result.append(record)
            print(name,record["cards"],[m["z"] for m in marks],sum(x["label"]["win"] for x in record["probes"]),flush=True)
        print(put(h/"summary.json",dict(plan=plan,results=result,cpu=lab.cpu()-start)))
    finally:
        lab.close()


if __name__=="__main__":
    probe(sys.argv[1])
