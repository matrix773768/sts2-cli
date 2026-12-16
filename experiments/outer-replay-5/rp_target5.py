"""Body-only progress may reward ignoring a live add. Report the tradeoff explicitly."""
from rp_tables5 import *


def main():
    gate(90000000,False)
    panel=[]
    for t in read(JOB/"face/complete.json.gz")["refs"]:
        v=read_ref(t)
        if len(v["bouts"])==1:
            continue
        m=v["bouts"][1]["mark"]
        assert m["enemy"]=="QUEEN_BOSS"
        raw={b[0]:b[1] for b in m["raw"]}
        final={b[0]:b[1] for b in m["live"]}
        assert set(raw)=={"TorchHeadAmalgam","Queen"}
        start=sum(raw.values())
        body=raw["Queen"]-final.get("Queen",0)
        add=raw["TorchHeadAmalgam"]-final.get("TorchHeadAmalgam",0)
        assert abs(m["z"]-body/raw["Queen"])<1e-9
        assert start-sum(final.values())==body+add
        panel.append(dict(seed=v["seed"],source=v["origin"]["sha256"],index=v["index"],arm=v["target"],
             entered=m["hp"],damage_to_body=body,damage_to_add=add,net_enemy_hp_lost=body+add,body_z=m["z"],
             add_dead=int(not final.get("TorchHeadAmalgam")),death_round=m["rounds"],hit=int(m["won"]),
             both=len(v["both"]),replaced=v["replaced"],proof=v["ref"]["sha256"]))
    cols=["entered","damage_to_body","damage_to_add","net_enemy_hp_lost","body_z","add_dead","death_round","hit","replaced","both"]
    diff=paired(panel,cols,"Q","A",("seed","source","index"))
    assert len(diff)==30 and all(v["entered"]==0 for v in diff)
    table("target/real",panel)
    table("target/exchange",diff)
    rows=trend(diff,cols,comparison="Q-A")
    for arm in "AQ":
        s=[v for v in panel if v["arm"]==arm]
        rows.extend(trend(s,cols,comparison=arm))
        print(arm,{k:round(avg(v[k] for v in s),4) for k in cols},flush=True)
    table("target/conditional",rows)
    print(len(diff),sum(t["body_z"]>0 for t in diff),sum(t["net_enemy_hp_lost"]>0 for t in diff))


if __name__=="__main__":
    main()
