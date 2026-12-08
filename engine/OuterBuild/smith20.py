"""Pair two distinct legal Smith targets without treating source duplicates as new data."""
from collections import Counter
from json import dumps
from statistics import fmean
from time import perf_counter

from paths20 import OUT, RAW, pin, read, save, sha
from analysis20 import interval
from labels20 import key, next_upgrade
from runtime20 import Lab
from sources20 import order


def signature(cards):
    return Counter(dumps(c,sort_keys=True,ensure_ascii=False) for c in cards)


def locks(lab):
    source=OUT/"build-plan-formal.json.gz"
    groups={}
    for b in read(source)["builds"]:
        if b["kind"]=="legal_rest":
            groups.setdefault(b["group"],b)
    out=[]
    for n,b in enumerate(groups.values()):
        row=b["root"]
        eligible=row["offers"]["rest"]
        smith,= [a for a in b["root_actions"] if "Smith" in eligible[int(row["menu"][a].split("idx: ")[1].split()[0])]]
        prefix=b["prefix"][:row["step"]]+[smith]
        r=lab.inspect(b["seed"],prefix)["public"]
        ranked=sorted((i for i,a in enumerate(r["legal"]) if i!=r["mask"] and a.startswith(("SmithCard {","UpgradeDeckCard {"))),
                      key=lambda i:order("smith-variant",b["seed"],r["legal"][i]))
        choices=[]
        prior=None
        for index in ranked:
            path=next_upgrade(lab,b["seed"],prefix,first=index)
            after=lab.inspect(b["seed"],path)["source"]
            current=signature(after["deck"])
            if choices and current==prior:
                continue
            choices.append(dict(prefix=path,option=r["legal"][index],knowledge=after))
            prior=current
            if len(choices)==2:
                break
        if len(choices)==2:
            out.append(dict(n=n,group=b["group"],seed=b["seed"],source=b["source"],choices=choices,
                            encounters={k:b["encounters"][k] for k in ("elite","boss")},
                            keys=[key(b["group"]+"-upgrade-variants",k) for k in range(8)]))
    plan=OUT/"smith-lock.json.gz"
    save(plan,dict(roots=out,source=sha(source),rule="public hash order, distinct visible deck multiset"))
    return plan,out


def run():
    begin=perf_counter()
    lab=Lab()
    try:
        plan,roots=locks(lab)
        rows=[]
        for root in roots:
            for room,enc in root["encounters"].items():
                for i,num in enumerate(root["keys"]):
                    sides=[]
                    for j,c in enumerate(root["choices"]):
                        q=dict(prefix=c["prefix"],enc=enc,hp="full",key=num)
                        r=lab.battle(root["seed"],q,"B2-NBC")
                        assert r["verified"]
                        raw=RAW/"smith"/f'{root["n"]}-{room}-{i}-{j}.json.gz'
                        save(raw,r)
                        sides.append(dict(action=c["option"],hp=r["hp"],win=r["win"],pots=r["fight"]["potions"],file=pin(raw)))
                    rows.append(dict(seed=root["seed"],room=room,key=num,arms=sides))
        # Frozen action order has no monotonic preference; magnitude is descriptive.
        deltas=[(r["seed"],r["arms"][1]["hp"]-r["arms"][0]["hp"]) for r in rows]
        save(OUT/"smith.json",dict(plan=sha(plan),rows=rows,groups=len(roots),
          mean_abs_key_HP=fmean(abs(v) for _,v in deltas),signed=interval(deltas,"smith"),
          flips=sum(a["win"]!=b["win"] for a,b in (r["arms"] for r in rows)),wall_s=perf_counter()-begin))
    finally:
        lab.close()


if __name__=="__main__":
    run()
