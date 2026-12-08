"""Post-seal checks for direct absolute comparisons and inherited terminal delays."""
from math import exp, log1p
from statistics import fmean

from bv_paths import OUT, open_pin, read, save, sha
from evaluate import world_bootstrap


def absolute():
    path=OUT/"confirmation-predictions.json.gz"
    rows=read(path)["rows"]
    absolute_hp=[]
    absolute_death=[]
    for row in rows:
        query=row["query"]
        if query["role"]!="confirm":
            continue
        z,y=zip(*(sample for fold in row["reference_folds"] for sample in fold.values()),strict=True)
        y=fmean(y)
        a,b=row["BV64"],row["baseline"]
        def cross_entropy(p):
            return fmean(max(0,p)+log1p(exp(-abs(p)))-p*label for label in z)
        absolute_hp.append((query["seed"],(a["value"]-y)**2-(b["value"]-y)**2))
        absolute_death.append((query["seed"],cross_entropy(a["logit"])-cross_entropy(b["logit"])))
    save(OUT/"absolute-paired.json",dict(model=sha(path),contrasts={
        "query_hp_sq_BV64_minus_control":world_bootstrap(absolute_hp),
        "death_bce_BV64_minus_control":world_bootstrap(absolute_death)}))


def endings():
    rows=[]
    for role in ("train","dev","confirm","marginal"):
        pack=read(OUT/f"labels-{role}-main.json.gz")
        for packet in pack["receipts"]:
            for i,v in enumerate(packet["results"]):
                if v["longest"]<32:
                    continue
                full=read(open_pin(packet["file"]))["evidence"][i]
                assert full["verified"] and full["fight"]["win"]
                longest,current=[],[]
                for q in full["queries"]:
                    choice=q.get("chance_override",q.get("chosen"))
                    wins=[(j,o["end"]["hp"]) for j,o in enumerate(q["options"])
                          if o["end"].get("terminal") and o["end"]["hp"]>0] if choice is not None else []
                    if wins and choice not in {j for j,h in wins}:
                        current.append(dict(step=q["step"],turn=q["turn"],win_hp=max(h for _,h in wins),
                                            chosen_quote=q["scores"][choice]))
                    else:
                        if len(current)>len(longest):
                            longest=current
                        current=[]
                if len(current)>len(longest):
                    longest=current
                assert len(longest)==v["longest"]
                rows.append(dict(role=role,world=packet["seed"],key=v["key"],enc=v["enc"],actions=len(full["actions"]),
                    before_max=v["h"],settled_hp=v["y"],max_hp_end=v["max_hp_end"],active_potions=v["pots"],
                    certified_streak=len(longest),events=longest,proof=packet["file"]))
    save(OUT/"ending-witnesses.json",dict(rows=rows,identity="B2-NBC",new_guard=False,all_resolved=True))


if __name__=="__main__":
    assert (OUT/"model-sealed.json").is_file()
    absolute()
    endings()
