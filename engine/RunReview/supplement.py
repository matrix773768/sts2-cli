"""Inspect skipped card packs on separate physical forks, and read the exact terminal inventory."""
from collect import *
from observer import BUILD

def main():
    donor=zipped(LOG/"donor-observed.json.gz")
    with worker("u4096",count=1) as w:
        witness=rows(w,[dict(CAP["job"],witness=True)])[0]
    assert witness["tape"]==donor["tape"]
    positions={"boss"+str(e["boss"]):e["pos"] for e in donor["entries"] if e["boss"]}
    for act in (1,2):
        positions[f"act{act}_end"]=next(d["i"] for d in donor["detail"] if d["act"]==act+1)
    positions["act3_end"]=len(donor["tape"])
    with worker("u4096",BUILD/"target/release/rep10a1_terminal.exe",1) as w:
        terminal=rows(w,[dict(CAP["job"],terminal_public=True)])[0]
        assert terminal["tape"]==donor["tape"] and terminal["status"]=="Victory"
        save(LOG/"terminal-inventory.json",terminal["terminal_public"])
        details={}
        for label,pos in positions.items():
            last=witness["detail"][pos-1]
            j=full(SEED,fixture_walk=donor["tape"][:pos-1],script=[[last["key"],last["native"]]],
                   terminal_public=True,one_step=True)
            row=rows(w,[j])[0];state=row["terminal_public"]
            assert row["script_hits"]==1
            if pos<len(donor["tape"]):
                seen=donor["detail"][pos]
                assert [[c["kind"],c["level"]] for c in state["deck"]]==seen["deck"]
                inv=seen.get("run_inventory",seen)
                assert state["potions"]==inv["potions"] and state["relics"]==inv["relics"]
            else:assert state==terminal["terminal_public"]
            details[label]=dict(prefix_length=pos,phase=state["phase"],cards=state["deck"],
                run_relics=state["relics"],run_potions=state["potions"],run_slots=state["potion_slots"])
            if label.startswith("boss"):
                b=witness["detail"][pos]["board"]
                details[label].update(live_relics=b["relics"],live_potions=b["potions"],live_slots=b["potion_slots"],
                    hp=b["hp"],max_hp=b["max_hp"],gold=b["gold"],powers=b["powers"])
        pretty(OUT/"build-card-details.json",details)
    result=[]
    for x in donor["detail"]:
        if not x["action"].startswith("SkipReward"):continue
        rewards=x["offers"]["rewards"]
        idx=int(x["action"].split(": ")[1].split(" ")[0])
        if dict(rewards)[idx]!="CardPick":continue
        prefix=donor["tape"][:x["i"]]
        job=full(SEED,fixture_walk=prefix)
        with worker("u4096",count=1) as w:
            menu=rows(w,[dict(job,witness=True,one_step=True)])[0]["detail"][0]
        assert x["menu"]==menu["full_menu"]
        take=menu["full_menu"].index(f"TakeReward {{ idx: {idx} }}")
        with worker("u4096",OBS,1) as w:
            copy=rows(w,[dict(job,script=[[menu["key"],take]],review="all")])[0]
        first,offer=copy["detail"][:2]
        for k in ("menu","hp","gold","potions","deck","relics","route"):
            assert first[k]==x[k],k
        assert first["native"]==take and copy["script_hits"]==1 and offer["phase"]=="CardReward"
        result.append(dict(step=x["i"],floor=x["floor"],cards=offer["offers"]["cards"],bundles=offer["offers"]["bundles"],
                           enchants=offer["offers"]["enchants"],actual="skipped unopened",fork="TakeReward",public_key=menu["key"]))
    pretty(OUT/"unopened-card-packs.json",result)

if __name__=="__main__":main()
