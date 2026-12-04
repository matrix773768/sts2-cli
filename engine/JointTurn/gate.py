"""Native legality, NoSL and feature distinction gates on development-only source worlds."""
from rollouts import *
from copy import deepcopy
from joint_features import encode
from joint_organizer import allocate
import numpy as np

def source(split,n):
    p.worlds.baseline(split,n)
    return p.worlds.roots(split,n)
def check_features(example):
    original=encode(example)
    variants=[]
    for name,alter in [
        ("player_power",lambda v:v["board"]["powers"].append(["Strength",2])),
        ("enemy_power",lambda v:v["board"]["enemies"][0]["powers"].append(["Vulnerable",2])),
        ("relic",lambda v:v["board"]["relics"].append(["Pocketwatch",3])),
        ("potions",lambda v:(v["board"]["potions"].append("BlockPotion"),v["board"]["potion_slots"].append(2))),
        ("draw_belief",lambda v:v["board"]["bag"].append([deepcopy(v["board"]["hand"][0]),1])),
        ("cost_modifier",lambda v:v["board"]["hand"][0]["cost_modifiers"].append([0,1])),
        ("forecast",lambda v:v["forecast"].__setitem__(0,["Attack"] if v["forecast"][0]!=["Attack"] else ["Debuff"]))
    ]:
        changed=deepcopy(example);alter(changed);new=encode(changed);assert original!=new,name
        variants.append(dict(feature=name,before=hashlib.sha256(j.dumps(original)).hexdigest(),after=hashlib.sha256(j.dumps(new)).hexdigest()))
    assert sum(allocate(16,{"use":1.,"target":3.,"order":5.,"aux":1.}).values())==16
    return variants

def native_gate(checkpoint):
    roots=source("gate",12)
    selection=roots[:48]
    sc=Scorer(checkpoint)
    records=[];effects=Counter();feature_witness=None;mechanism=[]
    for arm in ["B","C","D"]:
        jobs=[]
        for q,f in selection:
            acts=f["actions"]
            offsets={0,min(4,len(acts)-1)}
            for step in sorted(offsets):
                for mode in ("base","order","rng"):
                    jobs.append(dict(q,prefix=q["prefix"]+[a[1] for a in acts[:step]],one_step=True,detail=True,private_challenge=mode))
        for i in range(0,len(jobs),12):
            tasks=jobs[i:i+12]
            trace,_,views=sc.run(arm,tasks,detail=True)
            for z in range(0,len(trace),3):
                group=trace[z:z+3];q=tasks[z]
                def contract(w):
                    m,=w["search_log"]
                    return {k:v for k,v in m.items() if k not in ("generation_ns","scored")}
                a,b,c=map(contract,group)
                assert a==b==c,(arm,q["seed"],len(q["prefix"]))
                assert all(w["rows"][0]["native"]==group[0]["rows"][0]["native"] for w in group)
                assert a["stats"].get("invalid",0)==0,(arm,q["seed"])
                assert a["stats"].get("steps",0)<=a["limit"]
                if a.get("has_reference") is True:assert any(o["reference"] for o in a["options"])
                if "chosen" in a and not a.get("has_reference"):
                    assert a["options"][a["chosen"]]["actions"][0]==a["actor_witness"]["first"]
                effects.update(roots=1,actual_reveal="actual_reveal" in a,distinct_c=len(a["options"]),with_multiple=len(a["options"])>=2,
                    swapped_opportunity=sum(n for _,n in group[0]["rows"][0]["board"]["bag"])>=2)
                records.append([arm,q["seed"],len(q["prefix"]),hashlib.sha256(j.dumps(a,option=j.OPT_SORT_KEYS)).hexdigest()])
            # Mode variants are consecutive complete runs. Compare precise public inputs for the first request,
            # including legal menu, forecasts, draw belief and the actor's planned answer.
            grouped=[]
            for q,ans in views:
                if q["mode"]!="refresh":grouped.append((q,ans))
            assert len(grouped)==len(tasks)
            for z in range(0,len(grouped),3):assert grouped[z]==grouped[z+1]==grouped[z+2]
            if feature_witness is None:
                ex=next((q["organize"] for q,_ in views if q["organize"]["board"]["hand"] and q["organize"]["board"]["enemies"]),None)
                if ex:feature_witness=check_features(ex)
            for q,ans in views:
                if q["mode"]!="refresh":continue
                b=q["organize"]["board"];mechanism.append(dict(arm=arm,intent=q.get("intent"),left=q.get("left"),plan=ans["plans"][0],
                    hand=[c["kind"] for c in b["hand"]],enemies=[e["hp"] for e in b["enemies"]],energy=b["energy"]))
    assert feature_witness and effects["swapped_opportunity"] and effects["distinct_c"]>0
    write(OUT/"native-gate.json",dict(exe=bindings(EXE),actor=bindings(checkpoint),hidden_invariance=dict(effects),native_zero_invalid=True,
        feature_witness=feature_witness,menu_witness=records,selective_updates=mechanism[:32]))
if __name__=="__main__":native_gate(MODEL/"actor-stable-best.pt")
