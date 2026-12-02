"""Audit paired denominators, physical sequences, terminal outcomes and original controls."""
from collections import Counter,defaultdict
from functools import lru_cache
import statistics
from config import *

def moves(ep,start):
    edge=next(k for k,_ in ep["boundaries"] if k>=start)
    return [(s["key"],s["native"]) for s in ep["steps"][start:edge+1]]

@lru_cache(maxsize=4)
def source(name):return Archive(OUT/"collections"/name)

def main():
    summary=defaultdict(Counter);grades=Counter();stable=set();replicated=set()
    positions=Counter();states=set();returns=[];matched=Counter();examples=[];checked=0
    for filename in sorted((OUT/"follow-plans").glob("*.json.gz")):
        name=filename.name[:-8];arc=source(name)
        data=read(arc.directory/"verification.json.gz")
        assert data["design"]==read(filename)["design"]
        for case,result in zip(data["design"],data["results"],strict=True):
            assert case["root"]==result["root"]
            positions[case["divergence"]]+=1
            states.add((case["root"],case["key"]))
            arms={}
            for arm,r in result["arms"].items():
                ref=case["arms"][arm];eid=ref["ep"];i=ref["start"]
                record=arc._get(eid);ep=record["episode"]
                original=source(case["breadth"])._get(eid)
                assert original==record
                checked+=1
                validation=summary[arm];validation["templates"]+=1
                route=moves(ep,i);free=any(len(s["menu"])>1 for s in ep["steps"][i+1:i+len(route)])
                trials=r["trials"];assert len({t["rng"] for t in trials})==len(trials)==8
                exact=0;arms[arm]={}
                for t in trials:
                    ee=arc._get(t["ep"])["episode"];assert ee["root"]==case["root"]
                    assert ee["script_hits"]==i+1
                    assert [(s["key"],s["native"]) for s in ep["steps"][:i+1]]==[(s["key"],s["native"]) for s in ee["steps"][:i+1]]
                    identical=moves(ee,i)==route
                    assert not t["exact"] or identical
                    validation["trials"]+=1;validation["physical_sequence"]+=identical
                    validation["exact_signature"]+=t["exact"];validation["effect"]+=t["effect"];validation["wins"]+=t["win"]
                    exact+=t["exact"];arms[arm][t["rng"]]=t
                grade="replicated" if free and exact>=2 else "observed"
                grades[grade]+=1
                if grade=="replicated":replicated.add(ref["template_signature"])
                if free and exact>=6:stable.add(ref["template_signature"]);grades["stable"]+=1
                validation["free_suffix_templates"]+=free
            assert arms["base"].keys()==arms["alternative"].keys()
            for rng,t in arms["base"].items():
                alt=arms["alternative"][rng]
                returns.append(alt["reward"]-t["reward"])
                matched[f"wins_{int(t['win'])}_{int(alt['win'])}"]+=1
            if len(examples)<4 and case["divergence"]!="entrance":
                examples.append({k:case[k] for k in ("root","world","key","divergence","hp_difference","damage_difference","win_difference")})
    output=dict(cases=sum(positions.values()),positions=positions,distinct_root_state=len(states),
                checked_template_duplicates=checked,by_arm=summary,grades=grades,
                distinct_replicated_signatures=len(replicated),distinct_stable_signatures=len(stable),
                paired_streams=len(returns),paired_win_cells=matched,mean_alternative_reward_difference=statistics.mean(returns),
                median_alternative_reward_difference=statistics.median(returns),positive=sum(d>0 for d in returns),
                tied=sum(d==0 for d in returns),examples=examples)
    save_json(OUT/"paired-metrics.json",output)
    print(output["positions"],output["grades"],flush=True)

if __name__=="__main__":main()
