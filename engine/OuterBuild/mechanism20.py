"""Frozen paired entrance checks for naturally acquired low-HP and revival resources."""
from collections import Counter
from time import perf_counter

from paths20 import OUT, RAW, open_pin, pin, read, save, sha
from labels20 import chosen_query, key
from runtime20 import Lab

MECHANISMS={"RedSkull":4,"LizardTail":1,"FairyInABottle":1,"BoomingConch":2}


def select(lab):
    index=OUT/"sources-inventory.json.gz"
    out=[]
    coverage=Counter()
    for rec in sorted(read(index)["rows"],key=lambda r:r["seed"]):
        if "source" not in rec:
            continue
        packet=read(open_pin(rec["source"]))
        for mechanism,limit in MECHANISMS.items():
            if coverage[mechanism]>=limit:
                continue
            def has(state):
                return (mechanism in {x[0] for x in state["relics"]} or mechanism in state["potions"])
            rows=[r for r in packet["world"]["rows"] if r["pre"]["phase"]=="MapChoice" and has(r["pre"])
                  and r["menu"][r["action"]].startswith("Move {")]
            if not rows:
                continue
            row=rows[0]
            prefix=packet["world"]["tape"][:row["step"]]
            source=lab.inspect(rec["seed"],prefix)
            group=f'mechanism-{mechanism}-{rec["seed"]}'
            queries=chosen_query(source,group,0)
            need=("ordinary","elite") if mechanism=="BoomingConch" else ("elite",)
            out.append(dict(seed=rec["seed"],prefix=prefix,source=rec["source"],group=group,
                       mechanism=mechanism,public=source["source"],
                       encounters={room:queries[room] for room in need},
                       keys=[key(group,i) for i in range(4)]))
            coverage[mechanism]+=1
    assert all(coverage[k]==n for k,n in MECHANISMS.items()),coverage
    plan=OUT/"mechanism-lock.json.gz"
    save(plan,dict(roots=out,source=sha(index),purpose="separate validation only"))
    return plan,out


def run():
    begin=perf_counter()
    lab=Lab()
    try:
        plan,roots=select(lab)
        rows=[]
        for i,root in enumerate(roots):
            for room,enc in root["encounters"].items():
                for k,num in enumerate(root["keys"]):
                    for hp in ("full","actual",1):
                        query=dict(prefix=root["prefix"],enc=enc,key=num,hp=hp)
                        row=lab.battle(root["seed"],query,"B2-NBC")
                        assert row["verified"]
                        path=RAW/"mechanism"/f"{i}-{room}-{k}-{hp}.json.gz"
                        save(path,row)
                        entry=row["entry"]
                        board=entry["initial"]["board"]
                        before,after=entry["source"],row["after"]
                        tail_before={x[0]:tuple(x[1:]) for x in before["native_counters"]}.get("LizardTail")
                        tail_after={x[0]:tuple(x[1:]) for x in after["native_counters"]}.get("LizardTail")
                        rows.append(dict(root=i,seed=root["seed"],mechanism=root["mechanism"],enc=enc,room=room,key=num,
                            hp_rule=hp,entry_hp=entry["entry_hp"],initial_hp=board["hp"],max_hp=board["max_hp"],
                            strength=dict(board["powers"]).get("Strength",0),hand=len(board["hand"]),energy=board["energy"],
                            opening_relics=board["relics"],tail_before=tail_before,tail_after=tail_after,
                            fairy=before["potions"].count("FairyInABottle")-after["potions"].count("FairyInABottle"),
                            active_potions=row["fight"]["potions"],win=row["win"],final_hp=row["hp"],file=pin(path)))
        rs=[r for r in rows if r["mechanism"]=="RedSkull"]
        by={(r["root"],r["key"],r["hp_rule"]):r for r in rs}
        paired=[r["strength"]-by[(r["root"],r["key"],"full")]["strength"] for r in rs if r["hp_rule"]==1]
        assert paired and set(paired)=={3},paired
        assert any(r["tail_before"]!=r["tail_after"] for r in rows if r["mechanism"]=="LizardTail")
        assert any(r["fairy"] for r in rows if r["mechanism"]=="FairyInABottle")
        save(OUT/"mechanism.json",dict(plan=sha(plan),rows=rows,red_skull_delta=paired,wall_s=perf_counter()-begin))
    finally:
        lab.close()


if __name__=="__main__":
    run()
