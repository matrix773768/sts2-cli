"""Distinguish value head errors from candidate existence and deployment authority."""
from rollouts import *
from itertools import combinations
from statistics import mean
def summarize(tag):
    origin=RAW/f"diagnosis-candidate-modeled-roots{tag}.json.gz"
    packet=p.load(origin);roots=packet["roots"];actual={}
    for r in packet["forced"]:
        if r["valid"]:
            actual.setdefault(r["root"],{})[tuple(r["route"])]=r
    stats={k:Counter() for k in roots[0]["arms"]};score_pairs=Counter();score_diff=[]
    for r in roots:
        data=actual[r["index"]];order={}
        for arm,m in r["arms"].items():
            counts=stats[arm]
            paths=[tuple(t) for t in m["paths"]]
            valid=lambda route: route in data and data[route]["endpoints_equal"] and all(data[route]["endpoints_equal"])
            proved=[path for path in paths if valid(path)]
            q={tuple(route):score for route,score in m["scores"] if valid(tuple(route))}
            order[arm]=q
            counts.update(roots=1,plans=len(proved),scorable_roots=bool(q),scored=len(q),no_menu=not paths)
            if not m["deployed"]:
                counts.update(not_deployed=1,had_two_closed_without_deploy=len(proved)>=2,
                    had_no_reference=not m["reference"],active_reveal=m["active"] is not None)
            if not q:continue
            win=max(q,key=q.get)
            best=max(data[key]["actual_hp"] for key in q)
            counts.update(argmax_observed_shortfall=best-data[win]["actual_hp"],predicted_bias=sum(q[k]-data[k]["actual_hp"] for k in q),
                           mae_total=sum(abs(q[k]-data[k]["actual_hp"]) for k in q))
            for u,v in combinations(q,2):
                observed=data[u]["actual_hp"]-data[v]["actual_hp"];predicted=q[u]-q[v]
                if observed:
                    counts["observed_rank_pairs"]+=1
                    counts["rank_hits"]+=int(predicted*observed>0)
                    counts["rank_pred_ties"]+=int(predicted==0)
            true_selected=tuple(m["choice"])
            if m["deployed"] and true_selected in q:
                counts.update(actual_eligible_roots=1,actual_eligible_shortfall=best-data[true_selected]["actual_hp"])
        for a in ("K","C","S","D","B"):
            for route in order["A"].keys()&order[a].keys():
                val=abs(order["A"][route]-order[a][route])
                score_pairs[a]+=1;score_diff.append((a,val))
    summary={}
    for arm,k in stats.items():
        summary[arm]=dict(cost=dict(k),mean_eligible_shortfall=k["actual_eligible_shortfall"]/max(1,k["actual_eligible_roots"]),
            rank_hit=k["rank_hits"]/max(1,k["observed_rank_pairs"]),MAE=k["mae_total"]/max(1,k["scored"]),mean_bias=k["predicted_bias"]/max(1,k["scored"]))
    return dict(roles=Counter(r["label"] for r in roots),arms=summary,common_A_score_pairs=dict(score_pairs),
        common_A_score_max_diff={a:max(x for k,x in score_diff if k==a) for a in score_pairs})
def main():
    write(OUT/"diagnostic-ranking.json",{k or "general":summarize(k) for k in ("","-divergence") if (RAW/f"diagnosis-candidate-modeled-roots{k}.json.gz").is_file()})
if __name__=="__main__":main()
