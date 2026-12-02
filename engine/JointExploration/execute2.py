"""Equal-budget native executions. The same frozen binary serves all seven policies."""
from contextlib import ExitStack
from collections import Counter
from joint import *
from goals2 import grid,scale,draw_count
from candidates import seed_for

def condensed(r,j,sampled):
    z=r["effects"];path=r["path"]
    return dict(arm=r["arm"],rep=r["rep"],goal=r["goal"],rng=j["rng"] if sampled else None,
        strict=r["strict"],alive=r["alive"],boundary=r["boundary"],route=r["physical_route"],succ=r["successor"],
        start=r["start"],end=r["end"],flags=r["start_flags"],end_flags=r["end_flags"],commit=r["callback_lock"],
        damage=z["damage"],loss=z["player_hit_loss"],heal=z["player_healing"],drinks=z["drinks"],strength=z["strength"],
        powers=z["powers"],growth=r.get("growth"),setup=r["setup_payoff"],effects=z,
        path=[[v["key"],v["native"],v["action"],v["card"],v["remaining"],v["prep"]] for v in path],
        first_logits=path[0]["logits"] if path else [],events=[[e["damage"],e["loss"],e["recovery"]] for e in r["events"]])

def produce(panel):
    lock=js(RESULT/"grid-lock.json")
    assert assets.sha(HERE/"goals2.py")==lock["source_sha256"]
    if panel=="confirm":assert (RESULT/"mix-lock.json").is_file()
    ss=gz(OUT/(panel+".json.gz"));out=OUT/panel;out.mkdir(exist_ok=True)
    cache={}
    with ExitStack() as stack:
        resident={}
        for label,weight in (("dynamic",HEAD),("neutral",NEUTRAL)):
            w=stack.enter_context(workers(exe=EXE,scratch=OUT))
            for d in w.dirs:shutil.copyfile(assets.verify(weight),d/"demand.json")
            resident[label]=w
        for off in range(0,len(ss),8):
            dest=out/("%04d.json.gz"%(off//8))
            if dest.exists():continue
            batch=ss[off:off+8];groups=[];pools=[];verification=0
            for s in batch:
                z=scale(s["public"],draw_count(s));adaptive=grid(z,lock["rule"])
                groups.append(dict(world=s["world"],source=s["source"],kind=s["kind"],act=s["root"]["act"],enc=s["root"]["enc"],
                    family=s["family"],anchor=s["anchor"],scale=z,adaptive=adaptive,attempts=[]))
                pools.append(Pool())
            timing={};arms="ABCDEFG";shift=(off//8)%7
            for arm in arms[shift:]+arms[:shift]:
                jobs=[];keys=[];sampled=arm in "BDFG"
                for i,(s,g) in enumerate(zip(batch,groups)):
                    for rep in range(1 if arm=="A" else 9):
                        goal=(g["adaptive"] if arm in "EF" else GRID)[rep] if arm not in "AB" else None
                        j=dict(task(s,arm,rep),goal=goal,use_head=arm not in "AB",neutral=arm=="G",survey_sample=sampled)
                        assert j["rng"]==seed_for(s,rep)
                        jobs.append(j);keys.append((i,rep))
                start=time.monotonic()
                rows=run(resident["neutral" if arm=="G" else "dynamic"],jobs)
                native=time.monotonic()-start;t=time.monotonic()
                for (i,rep),j,row in zip(keys,jobs,rows,strict=True):
                    s=batch[i];r=extract(row,s,j,arm,rep,pools[i])
                    assert r["start"]==fingerprint(s["public"])
                    if arm in "ACE":assert all(v["logits"][v["slot"]]==max(v["logits"]) for v in r["path"])
                    if panel=="dev" and arm in "ABC":
                        shard=s["prior_shard"]
                        if shard not in cache:
                            cache[shard]={(g["spec"]["world"],a["arm"],a["rep"]):fingerprint(a) for g in gz(OLD/shard)["groups"] for a in g["attempts"]}
                        assert fingerprint(r)==cache[shard][s["world"],arm,rep],(s["world"],arm,rep)
                        verification+=1
                    r["growth"]=fingerprint([pools[i].boards[r["end"]]["powers"],pools[i].boards[r["end"]]["max_hp"],r["effects"]["inventory"]])
                    groups[i]["attempts"].append(condensed(r,j,sampled))
                timing[arm]=dict(native=native,decode=time.monotonic()-t,n=len(jobs))
            for g in groups:
                assert len(g["attempts"])==55 and len({r["start"] for r in g["attempts"]})==1
                for rep in range(9):assert len({r["rng"] for r in g["attempts"] if r["rep"]==rep and r["arm"] in "BDFG"})==1
            zipout(dest,dict(groups=groups,timing=timing,verified=verification))
            if off%32==0:print(panel,off+len(batch),len(ss),flush=True)
if __name__=="__main__":produce(sys.argv[1])
