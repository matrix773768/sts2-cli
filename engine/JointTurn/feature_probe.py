"""Explain which exact predicates disabled the explicit draw feature on natural inputs."""
from rollouts import *
from concurrent.futures import ThreadPoolExecutor

def examine(seed_cap=6):
    inputs=[]
    for role,base in [("U5313",ASSET/"trajectories/rep12a-v1"),("search",ASSET/"trajectories/rep12b-night-v1/g1")]:
        for split in ("train","dev"):
            inputs.extend((role,split,path) for path in sorted((base/split).glob("*.gz"))[:seed_cap])
    gates=("has_pending_choice","known_bottom","has_player_power","more_than_one_relic","fewer_than_five_remaining")
    def check(unit):
        role,split,path=unit;actual=p.load(path);jobs=[];wants=[]
        for w in actual:
            fs=w["settled"]
            end=fs[-1]["actions"][-1][0]+1 if fs else 0
            jobs.append(dict(seed=w["world"],native_tape=w["tape"][:end]))
            wants.append([[f["actions"][-1][0],f["hp"]] for f in fs])
        localized=Counter();powers=Counter();relics=Counter();simultaneous=Counter();examples=[]
        for i,(w,want) in enumerate(zip(p.wire.simulate(jobs,BUILD/"teacher-full.exe"),wants)):
            assert w["settlements"]==want
            for step,floor,turn,action,o in w["obs"]:
                b=o["board"]
                if not b["hand"]:continue
                checks=(b["choice"] is not None,bool(b["bottom"]),bool(b["powers"]),len(b["relics"])>1,len(b["top"])+sum(n for c,n in b["bag"])<5)
                localized["states"]+=1
                localized["available"]+=int(not any(checks))
                for k,v in zip(gates,checks):
                    localized[k]+=int(v)
                for j,k in enumerate(gates):
                    localized["removing_only_"+k]+=int(not any(checks[:j]+checks[j+1:]))
                localized["ignore_power_and_relic_only"]+=int(not any(checks[:2]+checks[4:]))
                for name,amount in b["powers"]:powers[name]+=1
                for name,amount in b["relics"]:relics[name]+=1
                simultaneous["+ ".join(k for k,v in zip(gates,checks) if v)]+=1
                if len(examples)<1:
                    examples.append(dict(world=w["world"],floor=floor,turn=turn,trace_offset=step,
                       powers=b["powers"],relics=b["relics"],top_count=len(b["top"]),draw_bag=sum(n for c,n in b["bag"]),bottom_count=len(b["bottom"]),blocked=[k for k,v in zip(gates,checks) if v]))
        return role,split,localized,powers,relics,simultaneous,examples
    result=Counter();powers=Counter();relics=Counter();multiple=Counter();examples=[];strata={}
    with ThreadPoolExecutor(6) as pool:
        for role,split,rows,pow_,rel,both,ex in pool.map(check,inputs):
            key=role+"/"+split
            strata.setdefault(key,Counter()).update(rows)
            result.update(rows);powers.update(pow_);relics.update(rel);multiple.update(both);examples.extend(ex)
    write(OUT/"diagnostic-draw-coverage.json",dict(world_source_shards=len(inputs),total=dict(result),strata={k:dict(v) for k,v in strata.items()},
      powers=powers.most_common(24),relics=relics.most_common(12),combinations=multiple.most_common(),examples=examples,
      caution="Removing predicate is coverage diagnosis only. An actual reusable probability estimator must prove deterministic draw-count and shuffle/zone semantics."))
if __name__=="__main__":examine()
