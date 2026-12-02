"""Accept ordinary-fight effects against post-action native event partitions."""
import sqlite3
import time
from collections import Counter
from config import *
from benchmark import plan

def check():
    start=time.perf_counter()
    tasks=[t for t in plan() if t["root"]["room"]!="Boss"]
    path=OUT/"label-panel"
    if not path.exists():
        produce(tasks,path,ordinary_labels=True,scratch=OUT/"scratch")
    archive=Archive(path)
    counts=Counter()
    examples={}
    with sqlite3.connect(path/"index.sqlite") as db:
        for eid in archive.index["episodes"]:
            item=archive._get(eid); ep=item["episode"]; edges=ep["boundaries"]
            counts["episodes"]+=1
            counts[ep["status"]]+=1
            for i,j,bi,kind,z,flags in db.execute("""select o.begin,o.end,o.boundary,r.horizon,r.z,r.flags
                from occurrence o join route r on r.id=o.route where o.ep=? and o.end=o.begin+1""",(eid,)):
                z=json.loads(z);s=ep["steps"][i];parts=item["events"]["steps"][i]
                if bi>=0:
                    ordinal=sum(step==i for step,c in edges[:bi])
                    assert parts[ordinal][0]==edges[bi][1]["draw"]
                    parts=parts[:ordinal+1]
                    end=edges[bi][1];ids=end["ids"];board=end["board"]
                else:
                    end=ep["steps"][j];ids=end["enemy_ids"];board=end["board"]
                roster=dict(zip(s["enemy_ids"],s["board"]["enemies"],strict=True))
                after=dict(zip(ids,board["enemies"],strict=True))
                hp=damage=0;hit=set();lethal=set()
                for label,evs in parts:
                    for uid,who,old,new,blocked,dealer,source,turn in evs:
                        actual=max(0,max(0,old)-max(0,new))
                        if who=="player":hp+=actual
                        elif uid in roster or uid in after:
                            damage+=actual
                            if actual:hit.add(uid)
                            if old>0>=new and (uid not in after or after[uid]["hp"]<=0):lethal.add(uid)
                assert z["damage"]==damage and z["player_hit_loss"]==hp
                assert z["hp"]==board["hp"]-s["board"]["hp"]
                assert set(z["observed_down"])==lethal and z["permanent_kills"] is None
                assert z["progress0"] is z["progress1"] is None
                assert set(z["roster_arrivals"])==after.keys()-roster.keys()
                assert set(z["roster_departures"])==roster.keys()-after.keys()
                assert bool(flags&1)==bool(lethal or z["victory"])
                assert z["victory"]==(int(ep["status"]=="BattleVictory") if kind=="terminal" else None)
                for name,val in dict(single=1,damage=damage>0,player_hit=hp>0,multitarget=len(hit)>1,
                        lethal=bool(lethal),targeted_down=bool(z["targeted_down"]),C=kind=="C",
                        terminal=kind=="terminal",before_endturn=kind=="terminal" and s["action"]!="EndTurn",
                        arrivals=bool(z["roster_arrivals"]),departures=bool(z["roster_departures"]),
                        returned_alive=bool(z["returned_alive"]),unassigned=bool(z["unassigned_events"])).items():
                    if val:
                        counts[name]+=1
                        examples.setdefault(name,[eid,i,bi])
    assert all(counts[k] for k in ("damage","player_hit","lethal","multitarget","C","before_endturn","targeted_down"))
    result=dict(counts=counts,examples=examples,elapsed=time.perf_counter()-start)
    save_json(OUT/"labels.json",result)
    print(result["counts"],flush=True)

if __name__=="__main__":check()
