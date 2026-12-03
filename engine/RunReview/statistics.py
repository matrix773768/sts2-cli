"""Paired fixed-history, same-world and Act 1 summaries. Keep all assigned runs."""
from collections import Counter,defaultdict
from itertools import groupby
from collect import *
from reading import action,delta,snap

def mean(xs):
    xs=list(xs)
    return sum(xs)/len(xs) if xs else None

def stats(g):
    wins=[r for r in g if r["status"]=="BattleVictory"]
    return dict(n=len(g),wins=len(wins),status=dict(Counter(r["status"] for r in g)),
        hp_all=mean(r["hp"] for r in g),hp_won=mean(r["hp"] for r in wins),
        potions=mean(r["potions"] for r in g),rounds=mean(r["round"] for r in g))

def archived():
    night=assets.resolve("experiment-logs/rep10a-v1")
    locked=read(NIGHT/"independent-evaluation.json")
    result={}
    for tag in PINS:
        rows0=zipped(night/"final"/(tag+".json.gz"))["episodes"]["full"]
        rows1=[x for f in sorted((night/"full-replication").glob("*-"+tag+".json.gz")) for x in zipped(f)]
        def one(g):
            return dict(n=len(g),before=sum(1 not in r["boss"] for r in g),
                reached_failed=sum(1 in r["boss"] and 1 not in r["pass"] for r in g),
                passed=sum(1 in r["pass"] for r in g),status_before=dict(Counter(r["status"] for r in g if 1 not in r["boss"])),
                status_at=dict(Counter(r["status"] for r in g if 1 in r["boss"] and 1 not in r["pass"])))
        for k,group in (("primary",rows0),("replication",rows1)):
            lo,hi=locked["worlds"][k]
            assert [r["seed"] for r in group]==list(range(lo,hi+1))
        result[tag]=dict(primary=one(rows0),replication=one(rows1),combined=one(rows0+rows1))
    pretty(OUT/"archived-act1.json",result)

def fixed():
    roots=read(OUT/"fight-entries.json")
    summaries=[];direct=[]
    for root in roots:
        fp=root["floor"];ref=None
        for tag in MODELS:
            group=zipped(LOG/"fixed"/tag/f"{fp:02}.json.gz")
            assert [r["rng"] for r in group]==[SEED,*RNG]
            if ref is None:ref=group[0]["resources"]
            assert all(r["resources"]==ref and not r["interventions"] for r in group)
            g=[]
            for i,r in enumerate(group):
                rec=dict(model=tag,floor=fp,enc=root["enc"],rng=r["rng"],mode="T1.5" if i else "greedy",
                    status=r["status"],hp=r["final_hp"],potions=r["potions_used"],round=r["round"],steps=r["steps"],
                    last_enemies=r["trace"][-1][1] if r["trace"] else [],action_hash=r["actions_hash"])
                g.append(rec)
            direct.extend(g)
            summaries.append(dict(model=tag,floor=fp,enc=root["enc"],entry=ref,greedy=stats(g[:1]),sample=stats(g[1:])))
    pretty(OUT/"fixed-entry-summary.json",summaries)
    # One physical outcome per line for direct comparison and programmatic reads.
    lines(OUT/"fixed-entry-trials.jsonl",direct)
    return summaries

def lines(path,records):
    with path.open("w",encoding="utf8") as f:
        for r in records:f.write(json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n")

def view(x):
    return dict(hp=x["hp"],max_hp=x["max"],gold=x["gold"],cards=len(x["deck"]),up=sum(u>0 for _,u in x["deck"]),
                relics=len(x["relics"]),potions=len(x["potions"]),deck=x["deck"],
                relic_ids=[k for k,_ in x["relics"]],potion_ids=x["potions"],
                carried_potions=len(x.get("run_inventory",x)["potions"]))

def metrics(row):
    d=[x for x in row["detail"] if x["act"]==1]
    s=[x for x in row["settled"] if any(e["pos"]<len(row["tape"]) and e["act"]==1 and e["floor"]==x["floor"] for e in row["entries"])]
    first_boss=next((x for x in d if x["enc"] and x["enc"][2]==1),None)
    fights=[];floors=[];rests=Counter()
    for floor,things in groupby(d,key=lambda x:x["floor"]):
        g=list(things);b=[x for x in g if "board"in x]
        visit=g[0]
        last=g[-1]
        camp=[]
        for x in g:
            if x["action"].startswith("RestOption"):
                k=action(x).split(" ",1)[1].split(" ")[0];rests[k]+=1;camp.append(k)
        room="start" if not visit["route"] else visit["phase"]
        if b:
            en=b[0];settle=next((x for x in s if x["floor"]==floor),None)
            room=en["enc"][1]
            fights.append(dict(floor=floor,enc=en["enc"][0],room=room,entry_hp=en["hp"],settled=settle,
                        entry=view(en),loss=sum(delta(x)[1] for x in b),heal=sum(delta(x)[2] for x in b)))
        floors.append(dict(floor=floor,room=room,coord=(visit["route"] or [None])[-1],start_hp=visit["hp"],
            last_hp=(last.get("after") or {}).get("hp"),rest=camp,loss=sum(delta(x)[1] for x in b),
            heal=sum(delta(x)[2] for x in b),enc=(b[0]["enc"][0] if b else None)))
    early=1 not in row["pass"];cause="Boss1 passed"
    if early:
        if row["status"]!="Death":cause=row["status"]
        elif s and not s[-1]["win"]:
            cause={"Elite":"Elite","Boss":"Boss","Normal":"Ordinary","Weak":"Ordinary"}.get(s[-1]["room"],s[-1]["room"])
        else:cause="Death outside settled combat"
    route=" / ".join(f"{x['coord'][0]},{x['coord'][1]}" for x in floors if x["coord"])
    next_act=next((x for x in row["detail"] if x["act"]==2),None)
    return dict(seed=row["seed"],rng=row["rng"],floor=row["floor"],status=row["status"],passed_bosses=row["pass"],
        action_hash=row["actions_hash"],act1_cause=cause,act1_fights=fights,act1_floors=floors,
        boss1_entry=view(first_boss) if first_boss else None,boss1_enc=first_boss["enc"][0] if first_boss else None,
        act1_exit=view(next_act) if next_act else None,rests=dict(rests),route=route)

def divergence(a,b):
    n=next((i for i,(x,y) in enumerate(zip(a["tape"],b["tape"])) if x!=y),None)
    if n is None:return dict(identical_prefix=min(len(a["tape"]),len(b["tape"])))
    x,y=a["detail"][n],b["detail"][n]
    public=("act","floor","enc","phase","deck","relics","potions","gold","hp","route","menu","board","offers")
    assert all(x.get(k)==y.get(k) for k in public)
    out=dict(step=n+1,floor=x["floor"],phase=x["phase"],enc=x["enc"],donor_action=action(x),other_action=action(y),
             donor_raw=x["action"],other_raw=y["action"],post_hp=[x["after"]["hp"],y["after"]["hp"]],
             post_gold=[x["after"]["gold"],y["after"]["gold"]])
    def checkpoints(r):
        out={}
        for v in r["detail"][n+1:]:
            key=(v["act"],v["floor"])
            if key not in out and key!=(x["act"],x["floor"]):out[key]=v
        return out
    p,q=checkpoints(a),checkpoints(b)
    for k,v in p.items():
        if k not in q:continue
        u=q[k]
        reasons=[s for s,t in (("HP≥10",abs(v["hp"]-u["hp"])>=10),("金币≥30",abs(v["gold"]-u["gold"])>=30),
            ("牌组",sorted(v["deck"])!=sorted(u["deck"])),("遗物",v["relics"]!=u["relics"]),("药水",v["potions"]!=u["potions"])) if t]
        if reasons:
            out["first_resource_fork"]=dict(act=k[0],floor=k[1],reason=reasons,donor=view(v),other=view(u),
                locations=[(v["route"] or [None])[-1],(u["route"] or [None])[-1]])
            break
    return out

def paired():
    donor=zipped(LOG/"donor-observed.json.gz");groups={}
    for tag in MODELS:
        own=[]
        for i in range(33):
            r=zipped(LOG/"same-observed"/tag/f"{i:02}.json.gz")
            v=metrics(r);v.update(model=tag,ordinal=i,mode="T1.5" if i else "greedy",divergence=divergence(donor,r))
            own.append(v)
        groups[tag]=own
    save(LOG/"same-world-processed.json.gz",groups)
    lines(OUT/"same-world-paired.jsonl",[{k:v for k,v in x.items() if k not in ("act1_fights","act1_floors")} for g in groups.values() for x in g])
    def summary(g):
        fields=("hp","max_hp","gold","cards","up","relics","potions")
        return dict(n=len(g),wins=sum(x["status"]=="Victory" for x in g),status=dict(Counter(x["status"] for x in g)),
            floor=mean(x["floor"] for x in g),boss1_reached=sum(x["boss1_entry"] is not None for x in g),
            boss_pass=[sum(i in x["passed_bosses"] for x in g) for i in range(1,5)],
            boss1_entry={k:mean(x["boss1_entry"][k] for x in g if x["boss1_entry"]) for k in fields},
            act1_exit={k:mean(x["act1_exit"][k] for x in g if x["act1_exit"]) for k in fields},
            causes=dict(Counter(x["act1_cause"] for x in g)))
    pretty(OUT/"same-world-summary.json",{tag:dict(greedy=summary(g[:1]),sample=summary(g[1:])) for tag,g in groups.items()})

def development():
    answer={}
    for tag in DEV:
        lite=[]
        g=[metrics(zipped(LOG/"dev-observed"/tag/f"{i:03}.json.gz")) for i in range(len(WORLDS))]
        assert [r["seed"] for r in g]==WORLDS
        save(LOG/"development-processed"/(tag+".json.gz"),g)
        levels={};enc=defaultdict(list);routes=defaultdict(list);boss=defaultdict(list)
        for r in g:
            for f in r["act1_fights"]:enc[f["enc"]].append(f)
            for floor in r["act1_floors"]:
                # Count each exposed map node once, including failures on and after it.
                if floor["coord"]:
                    k=f"{floor['floor']}/{floor['coord'][0]}/{floor['room']}"
                    routes[k].append(r["act1_cause"])
            if r["boss1_entry"]:
                result="won" if 1 in r["passed_bosses"] else "failed"
                for key in ("all",r["boss1_enc"]):boss[(key,result)].append(r)
            lite.append({k:v for k,v in r.items() if k not in ("act1_fights","act1_exit")}|dict(model=tag))
        for floor in range(1,17):
            sub=[r for r in g if any(t["floor"]==floor for t in r["act1_floors"])]
            if sub:
                levels[floor]=dict(reached=len(sub),cumulative_loss=mean(sum(t["loss"] for t in r["act1_floors"] if t["floor"]<=floor) for r in sub),
                    floor_loss=mean(sum(t["loss"] for t in r["act1_floors"] if t["floor"]==floor) for r in sub),
                    cumulative_heal=mean(sum(t["heal"] for t in r["act1_floors"] if t["floor"]<=floor) for r in sub))
        def boss_stats(rs):
            fields=("hp","max_hp","potions","carried_potions","gold","relics","cards","up")
            cards=Counter(k for r in rs for k in set(c[0] for c in r["boss1_entry"]["deck"]))
            return dict(n=len(rs),**{k:mean(r["boss1_entry"][k] for r in rs) for k in fields},card_presence=dict(cards),
                        rest=mean(r["rests"].get("Rest",0) for r in rs),smith=mean(r["rests"].get("Smith",0) for r in rs))
        answer[tag]=dict(n=len(g),causes=dict(Counter(r["act1_cause"] for r in g)),levels=levels,
            camp=dict(sum((Counter(r["rests"]) for r in g),Counter())),
            encounters={k:dict(entered=len(xs),death=sum(bool(x["settled"] and not x["settled"]["win"]) for x in xs),mean_loss=mean(x["loss"] for x in xs),
                hp_in=mean(x["entry_hp"] for x in xs)) for k,xs in enc.items()},
            routes={k:dict(Counter(xs)) for k,xs in routes.items()},boss={k+"/"+out:boss_stats(xs) for (k,out),xs in boss.items()})
        world_dir=OUT/"development-worlds"
        world_dir.mkdir(exist_ok=True)
        lines(world_dir/(tag+".jsonl"),lite)
    pretty(OUT/"development-act1.json",answer)

if __name__=="__main__":
    archived();fixed();paired();development()
