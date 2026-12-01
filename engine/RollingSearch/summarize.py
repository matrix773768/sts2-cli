"""Aggregate matched roots, cluster uncertainty by world, and score held-state continuations."""
from collections import Counter, defaultdict
from itertools import combinations
import argparse
import json
import re
import numpy as np
from diagnostics import panel
from evaluate import RESULT, assets, read, loadgz

def mean(x):
    x=list(x)
    return float(np.mean(x)) if x else None

def stats(x):
    x=list(x)
    return dict(n=len(x),mean=mean(x),p50=float(np.median(x)) if x else None,
                p95=float(np.quantile(x,.95)) if x else None)

def sign(x):return int(x>1e-6)-int(x < -1e-6)
def signs(x):return dict(Counter({str(k):v for k,v in Counter(sign(i) for i in x).items()}))
def hp(r):return r["final_hp"] if r["status"]=="BattleVictory" else 0
def win(r):return int(r["status"]=="BattleVictory")
def asset_index(name):return assets.resolve("experiment-logs/"+name+"/index.json")

def cluster(diff,worlds):
    sums=defaultdict(list)
    for s,x in zip(worlds,diff):sums[s].append(x)
    sizes=np.array([len(v) for v in sums.values()])
    totals=np.array([sum(v) for v in sums.values()])
    ids=np.random.default_rng(81236).integers(0,len(sums),(8192,len(sums)))
    boot=totals[ids].sum(1)/sizes[ids].sum(1)
    return dict(mean=mean(diff),ci95=np.quantile(boot,[.025,.975]).tolist(),paired_signs=signs(diff))

def natural_summary(roots,data,idx):
    out=dict(roots=len(roots),worlds=len({r["seed"] for r in roots}),act=dict(Counter(r["act"] for r in roots)),
             room=dict(Counter(r["room"] for r in roots)),encounters=len({r["enc"] for r in roots}))
    for arm,rows in data.items():
        turns=[t for r in rows for t in r["decisions"]]
        assert all(len(r["decisions"])==r["steps"] for r in rows)
        n=len(turns); wins=[r for r in rows if win(r)]
        out[arm]=dict(wins=len(wins),rate=len(wins)/len(rows),settled_hp=mean(map(hp,rows)),
                      victory_net_loss=mean(r["entry_hp"]-hp(r) for r in wins),
                      potions_per_win=mean(r["potions_used"] for r in wins),
                      potions_per_root=mean(r["potions_used"] for r in rows),
                      reward=mean(r["reward"] for r in rows),steps=n,
                      steps_per_fight=n/len(rows),wall=idx[arm]["wall"],
                      call_time_ms=stats(t["ns"]/1e6 for t in turns),
                      fight_time_ms=stats(r["fight_ns"]/1e6 for r in rows))
        for k in ("calls","transfers"):
            tot=sum(t[k]+int(k=="transfers") for t in turns)
            out[arm][k]=dict(total=tot,per_decision=tot/n,per_fight=tot/len(rows))
    a,d=data["A"],data["D"]
    assert all(x["id"]==y["id"]==j["id"] and x["entry_hp"]==y["entry_hp"] for x,y,j in zip(a,d,roots))
    out["paired"]={k:cluster([fn(y)-fn(x) for x,y in zip(a,d)],[r["seed"] for r in roots])
                   for k,fn in (("pass",win),("hp",hp),("reward",lambda r:r["reward"]))}
    turns=[t for r in d for t in r["decisions"]]
    out["search"]={k:sum(t[k] for t in turns) for k in ("covered","comparable","changed","old_offered","old_match",
                    "old_legal","old_only","retained_first","old_hand_shift","terminal_nodes","unknown","chance",
                    "unsettled","unbound_routes","exact_edges","sample_edges","outcomes")}
    out["search"]["fight_coverage"]={k:sum(any(t[k] for t in r["decisions"]) for r in d) for k in ("covered","changed","old_only")}
    out["search"]["depth"]=dict(Counter(t["depth"] for t in turns))
    out["search"]["modes"]=dict(Counter(m for t in turns for m in t["modes"]))
    out["search"]["changed_predicted_gain"]=stats(t["score"]-t["actor_child"] for t in turns if t["changed"])
    out["search"]["selected_method"]=dict(Counter(t["modes"][t["paths"].index(t["selected_native"])] if t["covered"] else "actor" for t in turns))
    return out

def histories_summary(roots,data):
    out={}
    for j,a,d in zip(roots,data["A"],data["D"]):
        t=d["decisions"][0]; obs=d["detail"][0]
        slam=[]
        for rank,n in enumerate(t["rank"],1):
            m=re.search(r"PlayCard \{ hand_idx: (\d+)",obs["menu"][n])
            if m and obs["board"]["hand"][int(m[1])]["kind"]=="BodySlam":slam.append(rank)
        out[j["id"]]=dict(entry=d["entry_hp"],block=obs["board"]["block"],enemy_hp=[e["hp"] for e in obs["board"]["enemies"]],
                          A=dict(win=win(a),hp=hp(a),potions=a["potions_used"]),D=dict(win=win(d),hp=hp(d),potions=d["potions_used"]),
                          actor=t["greedy"],picked=t["picked"],first_score=t["score"],slam_ranks=slam,covered=t["covered"],
                          depth=t["depth"],changed=sum(x["changed"] for x in d["decisions"]),steps=d["steps"],
                          old_only=sum(x["old_only"] for x in d["decisions"]))
    return out

def diagnose(idx):
    queries=loadgz(assets.verify(idx["queries"]))
    outcomes=loadgz(assets.verify(idx["outcomes"]))
    out=dict(original=idx["original_greedy"],invariance=idx["hidden_invariance"],known=idx["known"],
             forced=len(outcomes))
    pairs=Counter(); extreme=[]; rank_states=0; better=[]; diff_paths=[]; selected_by_depth=defaultdict(list)
    prune=[]; widths=defaultdict(list); totals=defaultdict(list)
    for r in queries:
        result={tuple(map(int,k.split(","))):outcomes[i]["reward"] for k,i in r["outcomes"].items()}
        if "width_depth" in r["tags"]:
            p,q=tuple(r["selected"]),tuple(r["reference"])
            widths[(r["top"],r["limit"],"historical" if "/" not in r["root"] else "natural")].append(
                (p!=q,p[0]!=q[0],len(p),r["n_nodes"],r["reference_nodes"],result[p]-result[q]))
            continue
        if "pruning" in r["tags"]:
            top=[result[(a,)] for a in r["rank"][:3]]
            beyond=[result[(a,)] for a in r["rank"][3:]]
            prune.append(max(beyond)-max(top))
        if set(r["tags"])=={"pruning"}:continue
        nodes=[(tuple(p),n[1],n[2],m) for p,n,m in zip(r["paths"],r["nodes"],r["modes"])]
        if "ranking" in r["tags"]:
            rank_states+=1
            child=[(pr,result[p]) for p,pr,term,m in nodes if len(p)==1]
            for (x,y),(xx,yy) in combinations(child,2):
                pred=sign(xx-x);true=sign(yy-y)
                pairs["pred_tie" if not pred else "real_tie" if not true else "agree" if pred==true else "reverse"]+=1
            child.sort(key=lambda e:e[0])
            if sign(child[-1][0]-child[0][0]):
                extreme.append((child[-1][0]-child[0][0],child[-1][1]-child[0][1],
                                child[-1][0]-child[-1][1],child[0][0]-child[0][1]))
            for p,pr,term,m in nodes:
                totals[("terminal" if term else m,len(p))].append((pr,result[p]))
        if "changed" in r["tags"]:
            selected=tuple(r["selected"]);g=result[(r["greedy"],)]
            better.append(result[(r["picked"],)]-g)
            diff_paths.append(result[selected]-g)
            selected_by_depth[len(selected)].append((r["score"],result[selected]))
    out["ranking"]=dict(states=rank_states,pairs=dict(pairs),distinct_extremes=len(extreme),
                       predicted_spread=mean(x[0] for x in extreme),real_spread=mean(x[1] for x in extreme),
                       high_bias=mean(x[2] for x in extreme),low_bias=mean(x[3] for x in extreme),
                       realized_extremes=signs(x[1] for x in extreme))
    out["changed"]=dict(states=len(better),first_delta=mean(better),first_signs=signs(better),sequence_delta=mean(diff_paths),sequence_signs=signs(diff_paths))
    def calibration(rows):
        return dict(n=len(rows),pred=mean(x for x,y in rows),real=mean(y for x,y in rows),mae=mean(abs(x-y) for x,y in rows),
                    max_abs=max(abs(x-y) for x,y in rows))
    out["calibration"]={f"{m}/{d}":calibration(rows) for (m,d),rows in sorted(totals.items())}
    out["changed_selected"]={d:calibration(rows) for d,rows in selected_by_depth.items()}
    out["prune"]=dict(states=len(prune),outside_minus_top=signs(prune),mean_difference=mean(prune))
    out["wider"]={f"{k}/{d}/{g}":dict(n=len(v),new_sequence=sum(x[0] for x in v),new_first=sum(x[1] for x in v),
        selected_depth=mean(x[2] for x in v),nodes=mean(x[3] for x in v),ref_nodes=mean(x[4] for x in v),
        reward_delta=mean(x[5] for x in v),signs=signs(x[5] for x in v)) for (k,d,g),v in widths.items()}
    return out

def main(natural,history,diagnostic):
    n,h,d=map(asset_index,(natural,history,diagnostic))
    roots,data=panel(natural)
    hroots,hdata=panel(history)
    out=dict(natural=natural_summary(roots,data,read(n)),history=histories_summary(hroots,hdata),diagnostics=diagnose(read(d)))
    (RESULT/"results.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n",encoding="utf8")
    indices={k:assets.entry(p) for k,p in (("natural",n),("historical",h),("diagnostics",d))}
    conf=dict(arms=["A","D"],top=3,depth=3,world_split="REP-7B development",shuffle_seed=81023,
              workers=6,frozen_update=169,diagnostic_selection_seed=81129,world_bootstrap_seed=81236,
              world_bootstrap_replicates=8192,public_samples=8,exact_event_execution_limit=96,
              research_binary=read(n)["binary"],indices=indices)
    (RESULT/"config.json").write_text(json.dumps(conf,indent=2)+"\n",encoding="utf8")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("natural","history","diagnostic"):p.add_argument(name)
    a=p.parse_args();main(a.natural,a.history,a.diagnostic)
