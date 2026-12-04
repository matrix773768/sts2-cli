"""Extract interpretable causes from the saved native candidate and failure tapes."""
from rollouts import *
from collections import defaultdict
from statistics import mean

def compact_cases():
    output=[]
    for suffix in ("","-D"):
        idx=read(OUT/("diagnostic-case-index"+suffix+".json"))
        for case in p.load(ASSET/idx["artifact"]["path"]):
            a=case["arms"]["A"];k=case["challenger"];b=case["arms"][k]
            step=next((i for i,(v,w) in enumerate(zip(a["actions"],b["actions"])) if v!=w),None)
            assert step is not None,(case["world"],k)
            al=a["states"][step];bl=b["states"][step]
            is_public_same=al["board"]==bl["board"] and al["physical"]==bl["physical"]
            assert is_public_same
            def plan_and_origin(record):
                here=next((m for m in record["menus"] if m["step"]==step),None)
                active=next((m for m in reversed(record["menus"]) if "chosen" in m and m["step"]<=step<m["step"]+len(m["options"][m["chosen"]]["actions"])),None)
                m=here or active
                if not m:return dict(mode="frozen_step",query=None)
                chosen=m.get("chosen")
                plan=m["options"][chosen]["actions"] if chosen is not None else None
                indices=m.get("scored_indices",list(range(len(m["options"]))))
                scores=m.get("scored",{}).get("raw",[])
                return dict(mode="chosen_C" if plan else "active_reveal" if "actual_reveal" in m else "fallback_or_commit",
                    query=m["step"],chosen_plan=plan,n_C=len(m["options"]),candidate_actions=[t["actions"] for t in m["options"]],
                    C_values=[[idx,score] for idx,score in zip(indices,scores)],reference=m.get("has_reference"),ref_exit=m.get("reference_exit"),
                    actual_reveal=m.get("actual_reveal"),committed_replan=m.get("committed_replan"))
            def play(x):
                native=x["native"]
                for opt,label in zip(x["physical"],x["menu"]):
                    if opt[2]==native:return label
                return f"native:{native}"
            output.append(dict(world=case["world"],step=step,floor=al["floor"],encounter=case["enc"],room=case["room"],arm=k,hp_A=a["hp"],hp_new=b["hp"],
                A_action=play(al),new_action=play(bl),round=al["board"]["round"],A=plan_and_origin(a),new=plan_and_origin(b)))
    return output
def compare_sources():
    halves={}
    for suffix in ("","-divergence"):
        path=RAW/("diagnosis-candidate-modeled-roots"+suffix+".json.gz")
        x=p.load(path);count=defaultdict(Counter)
        actual=defaultdict(dict)
        for f in x["forced"]:
            if f["valid"]:actual[f["root"]][tuple(f["route"])]=f["actual_hp"]
        witnesses=[]
        for r in x["roots"]:
            pair_adversary=r["label"].removeprefix("first_divergence_").split("_") if suffix else []
            pairs=[("A",k) for k in ["K","C","S","D"]]+([tuple(pair_adversary)] if len(pair_adversary)==2 else [])
            for aa,bb in pairs:
                a,b=r["arms"][aa],r["arms"][bb];key=bb+"-"+aa;c=count[key];c["roots"]+=1
                x0,y0=tuple(a["choice"]),tuple(b["choice"])
                if x0[0]==y0[0]:continue
                c["first_action_differs"]+=1
                pool=[tuple(p) for p in b["paths"]]
                if a["deployed"]:
                    c["reference_arch_actually_deployed"]+=1
                    if x0 in pool:
                        c["baseline_complete_route_retained"]+=1
                        if not b["deployed"]:c["retained_but_blocked"]+=1
                        else:c["retained_but_ranked_differently"]+=1
                    elif any(x0[0]==v[0] for v in pool):c["same_first_different_completion"]+=1
                    else:c["first_action_absent"]+=1
                if b["active"] is not None:c["active_reveal"]+=1
                if not b["deployed"] and b["active"] is None:
                    c["committed_replan" if b["route_log"].get("committed_replan") is not None else "fallback"]+=1
                value=actual[r["index"]]
                if x0 in value and y0 in value:
                    c["selected_hp_delta"]+=value[y0]-value[x0]
                    c["selected_hp_n"]+=1
                    if len(witnesses)<30:
                        witnesses.append(dict(world=r["world"],floor=r["floor"],case=r["label"],A=aa,trial=bb,
                            baseline_route=x0,trial_route=y0,baseline_available=x0 in pool,hp_A=value[x0],hp_trial=value[y0],
                            trial_basis=b["route_log"].get("reference_exit"),trial_deploy=b["deployed"]))
        halves[suffix or "natural_failure_mix"]=dict(transitions={k:dict(v) for k,v in count.items()},witnesses=witnesses,roles=Counter(r["label"] for r in x["roots"]))
    return halves
def main():
    from importlib.util import module_from_spec,spec_from_file_location
    spec=spec_from_file_location("rep12d_audit",HERE/"audit.py")
    module=module_from_spec(spec)
    spec.loader.exec_module(module)
    module.coverage()
    write(OUT/"diagnostic-mechanism-summaries.json",dict(failure_tapes=compact_cases(),at_same_roots=compare_sources()))
if __name__=="__main__":main()
