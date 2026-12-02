"""Resource-use, prospective-goal, and observed setup sensitivity diagnostics."""
from collections import Counter,defaultdict
from survey import *
from coverage import cell

def main():
    rr={r["world"]:r for r in gz(OUT/"per-root.json.gz")}
    alternates=gz(OUT/"substitution-results.json.gz");examples={}
    indexed={(r["world"],r["arm"]):r for r in alternates}
    sums=defaultdict(Counter);setup=defaultdict(Counter);builds=defaultdict(set)
    for r in alternates:
        z=setup[r["source"]+"/"+r["part"]+"/"+r["arm"]];z["interventions"]+=1
        if r["retained"]:z["retained"]+=1
        elif r["test"]["cell"][0]!=r["alternate"][0]:z["endpoint_changed"]+=1
        else:z["same_endpoint_lost_attack_or_defense"]+=1
    for path in sorted((OUT/"shards").glob("*/*.gz")):
        for g in gz(path)["groups"]:
            s=g["spec"];w=s["world"];arms=defaultdict(list);builds[s["part"]].add(s["build"])
            for r in g["attempts"]:
                t=r["arm"];arms[t].append(r);z=r["effects"]
                for key in ("all",s["source"]+"/"+s["part"],s["source"]+"/"+s["part"]+"/"+s["kind"]):
                    m=sums[key+"/"+t];m.update(dict(trials=1,damage=z["damage"],loss=z["player_hit_loss"],
                        healing=z["player_healing"],absorbed=z["absorbed"],recovery=z["hp_recovery"],
                        consumed_potions=z["drinks"],discarded_potions=z["discard_potions"],strength_gain=(z["strength"]>0),
                        setup_payoff=r["setup_payoff"],death=not r["alive"],early_win=r["early_win"],
                        unassigned_damage_events=len(z["unassigned_events"])))
                    if t=="A":m["unassigned_grid_met"]+=sum(r["grid_met"]);m["grid_denominator"]+=9
                    else:m["unassigned_grid_met" if t=="B" else "assigned_grid_met"]+=r["grid_met"][r["rep"]];m["grid_denominator"]+=1
            for t,other in (("B","C"),("C","B")):
                alt=indexed.get((w,t))
                if not alt or alt["retained"] or s["source"]!="natural" or s["part"]!="validation":continue
                goal=alt["test"]["cell"]
                if goal[0]!=alt["alternate"][0] or goal in [list(cell(r)) for r in arms[other]+arms["A"] if r["alive"]]:continue
                if alt["test"]["card"] not in ("BattleTrance","PommelStrike","JugglingCard","Inflame"):continue
                cand=next(r for r in arms[t] if r["rep"]==alt["test"]["rep"])
                ex=dict(world=w,encounter=s["root"]["enc"],kind=s["kind"],arm=t,assigned=cand["goal"],
                        route=[x["card"] or x["action"] for x in cand["path"]],intervention=alt["test"],
                        measured=goal,after_substitution=alt["alternate"],comparison_front=rr[w]["front_cells"])
                examples.setdefault(t,[]).append(ex)
    save(RESULT/"secondary.json",dict(arms=sums,interventions=setup,examples={t:xs[:4] for t,xs in examples.items()},
                                       shared_build_signatures=len(builds["learning"]&builds["validation"])))

if __name__=="__main__":main()
