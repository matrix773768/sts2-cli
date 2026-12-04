"""Compare early reveal with the same native card instance after one certified deterministic prep action."""
from rollouts import *
from concurrent.futures import ThreadPoolExecutor
from statistics_value import clustered
from statistics import mean

def main():
    cfg=read(OUT/"protocol.json")["policy"];sc=Scorer(ASSET/cfg["checkpoint"]["path"])
    source=[]
    for pa in sorted((RAW/"development"/"B").glob("*.json.gz")):
        for r in p.load(pa)["rows"]:
            for m in r["menus"]:
                if "actual_reveal" in m:source.append((r,m))
    selected=[];per_type=Counter()
    for r,m in source:
        card=m["revealed_card"]
        if per_type[card]<(24 if card=="ShrugItOff" else 12):
            selected.append((r,m));per_type[card]+=1
        if len(selected)>=96:break
    assert selected
    stages=Counter();records=[]
    def go(pair):
        r,m=pair;reveal=m["actual_reveal"]
        q=p.full(r["world"],task="C",pct=0,act=1,floor=r["floor"],room=r["room"],enc=r["enc"],boss=int(r["room"]=="Boss"),
            prefix=r["source"]+r["actions"][:m["step"]],detail=True,one_step=True,measure_prefix=True,open=True)
        baseline,_,_=sc.run("A",[q],32,True)
        a=baseline[0];root=a["rows"][0]
        menu=a["search_log"][0]
        teacher=BUILD/"teacher-full.exe"
        old,=p.wire.simulate([dict(seed=q["seed"],native_tape=q["prefix"]+[reveal])],teacher)
        before=old["obs"][-1];ob=before[4]
        _,slot,target=next(x for x in ob["legal"] if x[0]==reveal)
        if slot<0:return "aux",None
        uid=ob["uids"][slot];foe=ob["enemy_ids"][target] if target>=0 else None
        shortlist=[]
        primary=root["native"]
        ranked=sorted(menu["options"],key=lambda c:(c["actions"][0]!=primary,-len(c["actions"]),c["rank"]))
        for candidate in ranked:
            prep=candidate["actions"][0]
            if prep!=reveal and prep not in shortlist and len(candidate["actions"])>=2:
                shortlist.append(prep)
        if not shortlist:return "no_deterministic_alternative",None
        # Try at most two already-certified first actions, before examining any terminal HP.
        for prep in shortlist[:2]:
            tail,=p.sim([dict(q,prefix=q["prefix"]+[prep])],p.wire.TEACH)
            if not tail["rows"]:continue
            fallback=tail["rows"][0]["native"]
            after,=p.wire.simulate([dict(seed=q["seed"],native_tape=q["prefix"]+[prep,fallback])],teacher)
            later=after["obs"][-1]
            if later[0]!=before[0]+1 or later[1:3]!=before[1:3]:continue
            ob2=later[4]
            if uid not in ob2["uids"][:len(ob2["board"]["hand"])]:continue
            pos=ob2["uids"].index(uid)
            bind=[act for act,sl,tar in ob2["legal"] if sl==pos and (ob2["enemy_ids"][tar] if tar>=0 else None)==foe]
            if bind:
                delayed=bind[0];break
        else:return "card_or_target_infeasible_after_prep",None
        record={k:v for k,v in q.items() if k not in ("one_step","detail")}
        outcomes=p.sim([dict(record,force=[reveal]),dict(record,force=[prep,delayed])],p.wire.TEACH)
        expected=([reveal],[prep,delayed]);proof=[]
        for e,w in zip(expected,outcomes):
            f,=w["settled"];actual=[x[1] for x in f["actions"]]
            assert actual[:len(e)]==e
            proof.append(dict(hp=f["hp"],win=f["win"],potions=f["potions"],actions=actual,C=f["cs"]))
        return "matched_delay",dict(world=r["world"],floor=r["floor"],room=r["room"],step=m["step"],card=m["revealed_card"],
           pre=q["prefix"],early=reveal,delay=[prep,delayed],choices_before=ob["legal"],choices_after=ob2["legal"],
           board_before=ob["board"],board_after_prep=ob2["board"],a_ref=menu["has_reference"],a_placed=menu.get("chosen"),
           early_result=proof[0],delayed_result=proof[1],prep_method="first action of a complete A menu with at least two actions")
    with ThreadPoolExecutor(8) as pool:
        for label,r in pool.map(go,selected):
            stages[label]+=1
            if r:records.append(r)
    stats={}
    for k,vals in [("all",records),("ShrugItOff",[r for r in records if r["card"]=="ShrugItOff"])]:
        if not vals:continue
        stats[k]=dict(fights=len(vals),source_worlds=len({v["world"] for v in vals}),held_outcome_hypothesis="positive favors a one-action delay",
           hp=clustered([r["world"] for r in vals],[r["delayed_result"]["hp"]-r["early_result"]["hp"] for r in vals]),
           rescues=sum(r["delayed_result"]["win"] and not r["early_result"]["win"] for r in vals),
           extra_deaths=sum(r["early_result"]["win"] and not r["delayed_result"]["win"] for r in vals))
    case=RAW/"diagnosis-active-reveal-timing.json.gz";write(case,records)
    write(OUT/"diagnostic-reveal-timing.json",dict(selected=len(selected),attributes=dict(per_type),stages=dict(stages),stats=stats,artifact=bindings(case),
       role="post-hoc deployed-root mechanism diagnostic with predeclared preparation selection, identical U5313 suffix. No new training labels, no use of remaining formal seeds."))
if __name__=="__main__":main()
