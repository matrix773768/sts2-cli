"""Read every published body, audit event/C partitions and summarize actual paired actions."""
import time
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from config import *
from effects import TARGET,CARD

@lru_cache(maxsize=8192)
def target_menu(menu):
    groups=defaultdict(set)
    for act in menu:
        match=TARGET.search(act)
        if match:groups[TARGET.sub("target: ?",act)].add(match[1])
    return any(len(v)>1 for v in groups.values())

def cards_to_boundary(ep,start):
    stop=next(k for k,_ in ep["boundaries"] if k>=start)
    kinds=[]
    for s in ep["steps"][start:stop+1]:
        m=CARD.search(s["action"])
        if m and s["action"].startswith("PlayCard"):
            card=ep["cards"][s["board"]["hand"][int(m[1])]]
            kinds.append((card["kind"],card["level"]))
    return kinds

def audit_one(name):
    tick=time.perf_counter()
    path=OUT/"collections"/name
    arc=Archive(path);stats=Counter();pairs=Counter();hp=Counter();hashes=set()
    for fn in sorted(set(v[0] for v in arc.index["episodes"].values())):
        block=arc.shard(fn)
        group=defaultdict(dict)
        for loc,item in enumerate(block):
            ep=item["episode"];eid=ep["id"]
            assert arc.index["episodes"][eid]==[fn,loc]
            assert ep["native"]==item["events"]["native"]==arc.index["native"]
            assert eid==item["events"]["episode"] and ep["world"]==item["root"]["seed"]
            assert split(ep["world"]) in name
            if name.startswith("follow-") and not ep["source"].startswith("retest-"):continue
            stats["episodes"]+=1
            hashes.add((ep["root"],ep["policy"]["pct"],ep["hash"]))
            if not name.startswith("follow-"):group[ep["root"]][ep["source"]]=ep
            done=defaultdict(list)
            for i,c in ep["boundaries"]:done[i].append(c["draw"])
            assert done[len(ep["steps"])-1][-1]==-1
            hp[(min(9,10*ep["entry"]["hp"]//max(1,ep["entry"]["max"])),ep["policy"]["pct"])]+=1
            for i,(s,parts) in enumerate(zip(ep["steps"],item["events"]["steps"],strict=True)):
                stats["decisions"]+=1
                full=item["menus"][s["full_menu"]];menu=item["menus"][s["menu"]]
                slot=s["chosen_slot"];idx=s["native"]
                assert full[idx]==menu[slot]==s["action"] and s["physical"][slot][2]==idx
                assert len(menu)==len(s["prob"])==len(s["logits"])
                assert [label for label,rows in parts]==done.get(i,[])+[-2]
                stats["C"]+=sum(draw>=0 for draw in done.get(i,[]))
                stats["multiple_target_options"]+=target_menu(tuple(full))
                stats["multi_enemy_decisions"]+=sum(e["hp"]>0 for e in s["board"]["enemies"])>=2
                for label,rows in parts:
                    for uid,whose,old,new,blocked,dealer,source,turn in rows:
                        stats["damage_events"]+=1
                        stats["player_loss" if whose=="player" else "nonplayer_loss"]+=max(0,max(old,0)-max(new,0))
        for rid,arms in group.items():
            assert set(arms)=={"reference","sample"}
            a,b=arms["reference"],arms["sample"]
            pairs["roots"]+=1
            pairs[f"wins_{int(a['status']=='BattleVictory')}_{int(b['status']=='BattleVictory')}"]+=1
            start=next((i for i,(x,y) in enumerate(zip(a["steps"],b["steps"])) if x["native"]!=y["native"]),None)
            if start is None:
                assert a["hash"]==b["hash"];pairs["identical_trace"]+=1;continue
            x,y=a["steps"][start],b["steps"][start]
            assert x["key"]==y["key"]
            pairs["divergent_trace"]+=1
            if TARGET.search(x["action"]) and TARGET.sub("?",x["action"])==TARGET.sub("?",y["action"]):
                pairs["different_target_same_action"]+=1
            ca,cb=cards_to_boundary(a,start),cards_to_boundary(b,start)
            if ca!=cb and Counter(ca)==Counter(cb):pairs["same_cards_different_order"]+=1
    result=dict(counts=stats,pairs=pairs,distinct_root_action_hashes_local=len(hashes),
                entry_hp_by_decile_and_floor={str(k):v for k,v in hp.items()},seconds=time.perf_counter()-tick)
    save_json(OUT/"raw-qa"/(name+".json"),result)
    return name

if __name__=="__main__":
    folder=OUT/"raw-qa";folder.mkdir(exist_ok=True)
    names=[p.stem for p in sorted((OUT/"receipts").glob("*.json")) if not (folder/(p.stem+".json")).exists()]
    with ProcessPoolExecutor(3) as exe:
        for i,name in enumerate(exe.map(audit_one,names)):
            if i%20==0:print(i,name,flush=True)
