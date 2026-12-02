"""Select observable divergences retrospectively, then freeze paired first-action continuations."""
import sqlite3
from collections import defaultdict
from config import *
from plans import tasks_for
from replay import script

def first_boundary(db,ep,i):
    bi,k=next((bi,k) for bi,(k,_) in enumerate(ep["boundaries"]) if k>=i)
    sig,z=db.execute("""select r.sig,r.z from occurrence o join route r on r.id=o.route
        where o.ep=? and o.begin=? and o.end=? and o.boundary=?""",(ep["id"],i,k+1,bi)).fetchone()
    return k+1,sig,json.loads(z)

def select(path,quota):
    out=[]
    arc=Archive(path)
    with sqlite3.connect(f"file:{(path/'index.sqlite').as_posix()}?mode=ro",uri=True) as db:
        groups=defaultdict(dict)
        for eid,root,source in db.execute("select id,root,source from episode"):
            groups[root][source]=eid
        for rid in sorted(groups,key=lambda key:digest([SALT,"follow",key])):
            pair=[arc._get(groups[rid][source]) for source in ("reference","sample")]
            root=pair[0]["root"];a,b=[r["episode"] for r in pair]
            i=next((j for j,(s,t) in enumerate(zip(a["steps"],b["steps"])) if s["native"]!=t["native"]),None)
            if i is None:continue
            if a["steps"][i]["key"]!=b["steps"][i]["key"]:raise ValueError("divergent public prefix")
            base,alt=[first_boundary(db,ep,i) for ep in (a,b)]
            x,y=base[2],alt[2]
            win=b["status"]=="BattleVictory" and a["status"]!="BattleVictory"
            hp=y["resolution_hp"]-x["resolution_hp"]
            dmg=y["damage"]-x["damage"]
            lethal=bool(set(y.get("observed_down") or y.get("permanent_kills") or [])
                       -set(x.get("observed_down") or x.get("permanent_kills") or []))
            if not (win or hp>=4 or (hp>=0 and (dmg>=8 or lethal))):continue
            arms={};tasks=tasks_for([root])
            for arm,ep,edge in (("base",a,base),("alternative",b,alt)):
                arms[arm]=dict(ep=ep["id"],start=i,end=edge[0],template_signature=edge[1])
                for repeat in range(8):
                    rng=root["seed"]+((101+repeat)<<32)
                    job=fight(root,ep["policy"]["pct"],rng,True)
                    job.update(prune=False,script=script(ep,i+1))
                    tasks.append(dict(root=root,model="latest",source="retest-"+arm,job=job))
            # A start immediately following a native C/draw is the next decision, distinct from C itself.
            turn_start=i==0 or any(k==i-1 and c["draw"]>=0 for k,c in a["boundaries"])
            case=dict(root=rid,world=root["seed"],arms=arms,breadth=path.name,key=a["steps"][i]["key"],
                      divergence="entrance" if i==0 else "turn-start" if turn_start else "within-turn",
                      hp_difference=hp,damage_difference=dmg,additional_down=lethal,win_difference=win)
            out.append((tasks,case))
            if len(out)==quota:break
    return out

def main():
    target=OUT/"follow-plans";target.mkdir(exist_ok=True)
    for partition in ("learning","validation"):
        plans=sorted(p for p in (OUT/"plans").glob(f"*-{partition}-*.json.gz"))
        for off in range(0,len(plans),6):
            group=plans[off:off+6]
            name=f"follow-{partition}-{off//6:03d}"
            dest=target/(name+".json.gz")
            if dest.exists() or not all((OUT/"receipts"/(p.name[:-8]+".json")).exists() for p in group):continue
            jobs=[];design=[]
            for path in group:
                source=OUT/"collections"/path.name[:-8]
                for tasks,case in select(source,max(1,round(len(read(path))*0.02))):
                    jobs.extend(tasks);design.append(case)
            if jobs:write(dest,dict(design=design,tasks=jobs))
            print(name,len(design),len(jobs),flush=True)

if __name__=="__main__":main()
