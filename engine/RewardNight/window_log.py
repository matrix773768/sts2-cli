"""Window-level produced inventory, effective decision shares, HP histograms and provenance."""
from collections import Counter, defaultdict
from night_inputs import *

def tally(counts):
    n=sum(counts.values())
    return dict(distinct=len(counts),effective=n*n/max(1,sum(x*x for x in counts.values())),max_share=max(counts.values(),default=0)/max(1,n))

def watch():
    sources=set();worlds=set();families=set();builds=set()
    overall=Counter(); step=CFG["window_updates"];u=step
    while time.time()<deadline("deadline")-60:
        ip=LOG/"inventory"/f"{u:06}.json"
        if not ip.exists():
            if (LOG/"supervisor.json").exists():return
            time.sleep(12);continue
        cutoff=ip.stat().st_mtime;counts=Counter();g=defaultdict(Counter);hp=defaultdict(Counter);fr=Counter();org=Counter()
        for i in range(u-step+1,u+1):
            rec=zipped(LOG/"updates"/f"{i:06}.json.gz")
            for d in rec["draws"]:
                s=d["stage"];counts[d["world"]]+=d["selected"];overall[d["world"]]+=d["selected"];fr[s]+=d["selected"]
                key=s+"/H"+str(d["hp"]);g[key]["draws"]+=1;g[key]["selected"]+=d["selected"]
                org[d["origin"]]+=1;hp["original"][d["h0"]]+=1;hp["entry"][d["entry"]]+=1
        before=(len(worlds),len(builds),len(families));seconds=0
        for p in sorted((LOG/"supply/training_worlds").glob("*.gz")):
            if p in sources or p.stat().st_mtime>cutoff:continue
            sources.add(p);b=zipped(p);seconds+=b["seconds"]
            worlds.update(w["seed"] for w in b["worlds"])
            for r in b["roots"]:builds.add(r["build"]);families.add(r["ancestor"])
        now=(len(worlds),len(builds),len(families));n=sum(fr.values());assert n==step*4096
        save(LOG/"windows"/f"{u:06}.json",dict(first=u-step+1,last=u,stock=read(ip),produced_world_build_family=now,
             new_world_build_family=[a-b for a,b in zip(now,before)],donor_batch_seconds=seconds,world_frames_window=tally(counts),
             world_frames_cumulative=tally(overall),frames=fr,frame_share={s:fr[s]/n for s in CFG["frame_shares"]},hp=hp,source_draws=org,by_stage_hp=g))
        u+=step
if __name__=="__main__":watch()
