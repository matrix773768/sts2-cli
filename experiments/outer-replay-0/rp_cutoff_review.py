"""Read-only supplemental adapter for a capped ongoing combat. Never used by production."""
import rp_transfer
import rp_readback
from rp_env import *
from rp_run import put

bound_battles=rp_readback.battle_rows


def settled_battles(w,cut):
    if w["status"]!="Truncated":
        return bound_battles(w,cut)
    assert w["steps"]==len(w["tape"])==2500
    assert w["ov_end"]["phase"]=="Combat" and w["ov_end"]["hp"]>0
    assert len(w["ov_fights"])==len(w["settled"])+1
    # The last encounter has an opening but no outcome. Keep it out of fight
    # averages. The original tape and partial combat stay in the proof archive.
    return bound_battles(dict(w,ov_fights=w["ov_fights"][:-1]),cut)


original_initialize=rp_transfer.initialize


def reader(cfg):
    original_initialize(cfg)
    rp_readback.battle_rows=settled_battles


def audit(name):
    # Reuse the unchanged, hash-checked reader and search classes. Only the
    # reporting projection above is specialized for this new termination type.
    rp_transfer.initialize=reader
    rp_transfer.execute(name,audit=True)
    release=JOB/"audit"/(name+".json.gz")
    incomplete=[]
    for group in read(release)["groups"]:
        for row in group["rows"]:
            if row["status"]!="Truncated":
                continue
            assert group["finish"]=="technical" and row is group["rows"][-1]
            assert "tests" not in row and "training" not in row
            entry=rp_readback.decode(group["summary"])["receipts"][row["index"]]
            raw=rp_readback.decode(entry)["file"]
            w=rp_readback.decode(raw)["record"]["world"]
            assert settled_battles(w,row["prefix"])==row["fights_detail"]
            incomplete.append(dict(seed=group["seed"],arm=group["arm"],index=row["index"],
                cpu=row["cpu"],steps=w["steps"],enemy=w["ov_fights"][-1]["enc"],hp=w["ov_end"]["hp"],
                floor=w["ov_end"]["floor"],completed=len(w["settled"]),file=raw))
    print(put(JOB/"audit"/(name+"-cutoff.json"),dict(review=sha(HERE/"rp_cutoff_review.py"),
              source=pin(release),incomplete=incomplete)))


if __name__=="__main__":
    if len(sys.argv)==4 and sys.argv[2]=="probe":
        name=sys.argv[1]
        cfg=read(JOB/"plans"/(name+".json"))
        reader(cfg)
        g=rp_readback.review(JOB/"panels"/name,cfg,int(sys.argv[3]),"L")
        assert g["finish"]=="technical" and g["rows"][-1]["status"]=="Truncated"
        print("preflight",g["seed"],len(g["rows"]))
    else:
        audit(sys.argv[1])
