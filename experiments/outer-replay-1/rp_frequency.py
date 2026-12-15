"""How often do complete, max-HP finishes lose to unresolved choices? Not a counterfactual return."""
from cradle import *
from rp_run import put
from collections import Counter


def run(tag):
    check()
    h=JOB/"frequency"/tag
    paths=sorted((JOB/"book").glob("*/*.json.gz"))
    assert len(paths)==48
    plan=put(h/"plan.json",dict(stride=20,books=[pin(f) for f in paths],code=sha(HERE/"rp_frequency.py")))
    summary=[]
    trials=0
    for p in paths:
        g=read(p)
        for d in g["rows"]:
            if not d["inside"] or d["index"]%20 or d["status"] not in ("Victory","Death"):
                continue
            check()
            trials+=1
            w=read(open_pin(d["file"]))["world"]
            calls={a["step"]:a for a in w["search_log"] if "chosen" in a}
            for meta,f in zip(w["ov_fights"],w["settled"]):
                if f["entry_step"]<d["prefix"]:
                    continue
                cap=meta["entry"]["max"]
                data=Counter()
                first=None
                for step,action,_ in f["actions"]:
                    if step not in calls:
                        continue
                    v=calls[step]
                    data["scored"]+=1
                    wins=[x for x in v["options"] if x["end"].get("terminal") and x["end"]["hp"]==cap]
                    if not wins:
                        continue
                    data["win_known"]+=1
                    c=v["chosen"]
                    option=v["options"][c]
                    if (not option["end"].get("terminal") and v["scores"][c]>cap and
                            not v.get("ending_recovery") and action==option["actions"][0]):
                        data["over"]+=1
                        if any(len(x["actions"])==1 and x["actions"][0]!=action for x in wins):
                            data["immediate"]+=1
                        if first is None:
                            first=[step,cap,v["scores"][c],len(wins)]
                summary.append(dict(seed=d["seed"],arm=d["arm"],index=d["index"],room=f["room"],
                    enemy=f["enc"],boss=f["boss"],end=f["hp"],counts=dict(data),first=first))
        print(g["arm"],g["seed"],trials,len(summary),flush=True)
    print(put(h/"summary.json.gz",dict(plan=plan,trials=trials,rows=summary)))


if __name__=="__main__":
    run(sys.argv[1])
