"""Swap one physical action at an identical public menu, then use the original greedy policy."""
from collect import *

def last_fight(row):
    return row["settled"][-1] if row["settled"] else {}

def choose_cases():
    donor=zipped(LOG/"donor-replay.json.gz")
    cases=[("donor-"+str(f),"u4096",donor,f) for f in (7,16,46)]
    fail=zipped(LOG/"same-world/u4096.json.gz")[0]
    cases.append(("same-world-greedy-boss4","u4096",fail,46))
    dev=[r for p in sorted((LOG/"development/u5313").glob("*.gz")) for r in zipped(p)]
    for label,test in [("boss",lambda x:x.get("boss")==1),
                       ("elite",lambda x:x.get("room")=="Elite" and x.get("floor",99)<16),
                       ("same-boss1",lambda x:x.get("enc")=="CEREMONIAL_BEAST_BOSS")]:
        rows_=[r for r in dev if r["status"]=="Death" and test(last_fight(r))]
        if rows_:
            row=rows_[0]
            cases.append(("development-"+label,"u5313",row,last_fight(row)["floor"]))
    return cases

def compact_board(b):
    return dict(hp=b["hp"],block=b["block"],energy=b["energy"],round=b["round"],
                hand=[[c["kind"],c["level"],c["cost"]] for c in b["hand"]],
                enemies=[[e["kind"],e["hp"],e["max_hp"],e["intent"],e["attack"]] for e in b["enemies"]])

def main():
    results=[]
    for label,tag,row,fl in choose_cases():
        entry=next(e for e in row["entries"] if e["floor"]==fl)
        root=dict(entry,seed=row["seed"],prefix=row["tape"][:entry["pos"]])
        job=fight(root)
        original=row["tape"][entry["pos"]:]
        picks=[]
        with worker(tag,count=1) as w:
            for depth in range(min(12,len(original))):
                walked=dict(job,fixture_walk=original[:depth],witness=True)
                one=rows(w,[dict(walked,one_step=True)])[0]
                state=one["detail"][0]
                menu=[a[2] for a in state["physical"]]
                greedy=state["native"]
                actual=original[depth]
                if actual not in menu:break
                if len(menu)>=2:
                    # Earliest actual/greedy difference, else earliest genuine choice.
                    if not picks or actual!=greedy:
                        picks=[(walked,state,menu,greedy,actual,depth)]
                    if actual!=greedy:break
                if len(original)<=depth+1 or (depth+1<len(original) and
                    entry["pos"]+depth+1>=len(row["acts"])):break
                # Stop on combat end even when the next decision is a reward.
                probe=rows(w,[dict(walked,one_step=True,script=[[state["key"],actual]])])[0]
                if probe["settled"]:break
            walked,state,menu,greedy,actual,depth=picks[0]
            order=sorted(range(len(menu)),key=lambda i:-state["logits"][i])
            choices=list(dict.fromkeys([actual,greedy]+[menu[i] for i in order]))[:3]
            alternatives=[]
            for a in choices:
                result=rows(w,[dict(walked,script=[[state["key"],a]])])[0]
                assert result["script_hits"]==1 and result["detail"][0]["key"]==state["key"]
                boundary=result["boundaries"][0] if result["boundaries"] else None
                b=compact_board(boundary[1]["board"]) if boundary else None
                s=state["board"]
                if b:
                    b.update(callback_draw=boundary[1]["draw"],after_local_action=boundary[0],
                             player_hp_delta=b["hp"]-s["hp"],
                             enemy_hp_sum_change=sum(e[1] for e in b["enemies"])-sum(e["hp"] for e in s["enemies"]))
                alternatives.append(dict(native=a,action=state["full_menu"][a],actual=a==actual,greedy=a==greedy,
                      next_boundary=b,status=result["status"],final_hp=result["final_hp"],potions=result["potions_used"],
                      last_round=result["round"],steps=result["steps"]))
        item=dict(case=label,model=tag,world=row["seed"],floor=fl,enc=entry["enc"],entry_resources=one["resources"],
                  local_depth=depth,physical_history=root["prefix"]+original[:depth],public_key=state["key"],
                  board=compact_board(state["board"]),full_menu=state["full_menu"],alternatives=alternatives)
        if not label.startswith("donor"):
            sample={}
            for m in MODELS:
                with worker(m) as w:
                    g=runs(w,[job]+[dict(job,sample=True,rng=n) for n in RNG])
                    sample[m]=[dict(rng=x["rng"],status=x["status"],hp=x["final_hp"],potions=x["potions_used"],round=x["round"]) for x in g]
            item["failure_root_trials"]=sample
        results.append(item)
    pretty(OUT/"counterfactuals.json",results)

if __name__=="__main__":main()
