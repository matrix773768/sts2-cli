"""Paired native amplitude trials and isolated same-stream interventions."""
from contextlib import ExitStack
from collections import Counter
import math
from amplitude import *
from candidates import seed_for
TEMPS=[1.,1.25,1.5,1.6,1.7,1.8,1.9,2.,2.25,2.5,3.]
def format_level(a):return format(a,"g")
def entropy(logits,t):
    top=max(logits);v=[(x-top)/t for x in logits];w=[math.exp(x) for x in v];z=sum(w)
    return math.log(z)-sum(p*x for p,x in zip(w,v))/z

def select_specs(panel):
    source="confirm" if panel in ("confirm","stream-confirm") else "dev"
    ss=gz(OUT/(source+".json.gz"))
    if panel in ("stream-dev","stream-confirm","greedy"):
        n=64 if panel!="stream-dev" else 32
        ss=[s for kind in "BC" for s in sorted((s for s in ss if s["kind"]==kind),key=lambda s:stable("amplitude-subset",s["world"]))[:n//4*(1 if kind=="B" else 3)]]
    return ss

def produce(panel):
    dev=panel in ("dev","stream-dev","greedy")
    lock={} if dev else js(RESULT/"selection.json")
    levels=LEVELS if dev else lock["levels"];temp=lock.get("temperature",1.5)
    ss=select_specs(panel);same=panel.startswith("stream")
    alphas=[("q" if panel=="greedy" else "s")+format_level(a) for a in levels]
    arms=alphas if same or panel=="greedy" else (["A","B","G","R"] if dev else ["A","B","G","H"])+alphas
    out=OUT/panel;out.mkdir(exist_ok=True)
    with ExitStack() as stack:
        ws={}
        for key,exe,head in [("dynamic",EXE,HEAD)]+([("neutral",EXE,NEUTRAL)] if "G" in arms else [])+([("reference",BASE,HEAD)] if "R" in arms else []):
            w=stack.enter_context(workers(exe=exe,scratch=OUT))
            for d in w.dirs:shutil.copyfile(assets.verify(head),d/"demand.json")
            ws[key]=w
        for off in range(0,len(ss),8):
            dest=out/("%04d.json.gz"%(off//8))
            if dest.exists():continue
            group=ss[off:off+8];records=[[] for s in group];pools=[Pool() for s in group];timing={}
            shift=off//8%len(arms)
            for t in arms[shift:]+arms[:shift]:
                jobs=[];keys=[]
                for i,s in enumerate(group):
                    for rep in range(1 if t=="A" else 9):
                        conditioned=t not in ("A","B","H")
                        j=dict(task(s,"C" if conditioned else "B",rep),sample=False,survey_sample=t!="A" and panel!="greedy",
                            use_head=conditioned,goal=GRID[rep] if conditioned else None,neutral=t=="G",
                            alpha=float(t[1:]) if t[0] in "sq" else 1.,temperature=temp if t=="H" else 1.5,
                            rng=seed_for(s,0 if same else rep))
                        jobs.append(j);keys.append((i,rep))
                now=time.monotonic();rr=run(ws["neutral" if t=="G" else "reference" if t=="R" else "dynamic"],jobs)
                for (i,rep),j,row in zip(keys,jobs,rr,strict=True):
                    s=group[i]
                    r=extract(row,s,j,"C" if j["use_head"] else "B",rep,pools[i]);p=r["path"];z=r["effects"]
                    assert r["start"]==fingerprint(s["public"])
                    if not j["survey_sample"]:
                        assert all(v["logits"][v["slot"]]==max(v["logits"]) for v in p)
                    logits=[v["logits"] for v in p];valid=[v for v in logits if len(v)>1]
                    ent={}
                    for te in (TEMPS if panel=="dev" and t=="B" else [j["temperature"]]):
                        ent[str(te)]=[sum(entropy(v,te) for v in valid),len(valid),entropy(logits[0],te) if logits and len(logits[0])>1 else None]
                    records[i].append(dict(arm=t,rep=rep,goal=j["goal"],rng=j["rng"],temp=j["temperature"],alpha=j["alpha"],
                        route=r["physical_route"],succ=r["successor"],boundary=r["boundary"],alive=r["alive"],strict=r["strict"],
                        a=z["damage"],l=z["player_hit_loss"],prep=r["setup_payoff"],drinks=z["drinks"],healing=z["player_healing"],
                        start=r["start"],end=r["end"],commit=r["callback_lock"],path=[[v["key"],v["native"],v["remaining"],v["action"]] for v in p],
                        first=logits[0] if logits else [],entropy=ent,steps=len(p),candidate_scores=sum(map(len,logits)),
                        full_digest=fingerprint(r),logit_digest=fingerprint(logits),deltas=[[e["damage"],e["loss"]] for e in r["events"]]))
                timing[t]=time.monotonic()-now
            for s,rs in zip(group,records):
                if "R" in arms:
                    for rep in range(9):
                        a,b=[next(r for r in rs if r["arm"]==t and r["rep"]==rep) for t in ("R","s1")]
                        assert a["full_digest"]==b["full_digest"] and a["logit_digest"]==b["logit_digest"]
                if same and "s0" in arms:assert len({r["route"] for r in rs if r["arm"]=="s0"})==1
            zipout(dest,dict(timing=timing,groups=[dict(world=s["world"],kind=s["kind"],source=s["source"],family=s["family"],attempts=rs) for s,rs in zip(group,records)]))
            if off%32==0:print(panel,off+len(group),len(ss),flush=True)
if __name__=="__main__":produce(sys.argv[1])
