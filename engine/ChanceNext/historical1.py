"""Strictly replay the statistics of the historical sample tables, including first-key K=1."""
from collections import Counter, defaultdict
from math import isfinite
from statistics import fmean

from paths1 import DOSES, OUT, PREVIOUS, RAW, open_pin, read, save, sha
from chance_analyze import clustered, error, group
from chance_design import rank, sample
from pipeline import digest

POLICIES=("P-A","P-S","P-H")
COUNT=16


def load_panel(stage):
    plan=read(PREVIOUS/f"{stage}-plan.json.gz")
    name="development" if stage=="development" else "independent-r2"
    refs=read(PREVIOUS/f"{name}-run.json")["results"]
    roots={r["id"]:r for r in plan["roots"]}
    records=[]
    unique=set()
    for ref in refs:
        record=read(open_pin(ref))
        root=roots.pop(record["id"])
        assert not record.get("error") and record["seed"]==root["job"]["seed"]
        assets=record["data"]
        fixed=read(open_pin(assets["menu"]))
        options=fixed["menu"]["options"]
        scores=fixed["menu"]["scores"]
        retain=fixed["retain"]
        ids=[a["id"] for a in retain]
        assert fixed["root"]==root and ids==["F",*record["retained"]]
        assert all(a["path"]==options[a["menu_index"]]["actions"] and
                   a["end"]==options[a["menu_index"]]["end"] and isfinite(a["score"]) and
                   a["score"]==scores[a["menu_index"]] for a in retain[1:])
        short=read(open_pin(assets["short"]))
        assert short["keys"]==[sample(root,"short-and-select",i) for i in range(32)]
        assert not unique.intersection(short["keys"])
        unique.update(short["keys"])
        assert all(r.get("verified") and r["candidate"]=="F" and isfinite(r["quote"]) and r["proof"]["sha256"]
                   and r["key"]==short["keys"][r["i"]] and r["actions"][0][1]==retain[0]["path"][0] and
                   r["physical"]==len(r["actions"]) and (
                      r.get("first_c",{}).get("step")==len(r["actions"])-1 or
                      (r.get("terminal") and r["quote"]==r["terminal"]["hp"] and r["hp"]==r["quote"]))
                   for r in short["rows"])
        by_policy=group(short["rows"],"policy")
        assert set(by_policy)==set(POLICIES)
        assert all([r["i"] for r in v]==list(range(32)) for v in by_policy.values())
        folds={}
        for fold in ("select","holdout"):
            batch=read(open_pin(assets[fold]))
            assert batch["keys"]==(short["keys"][:COUNT] if fold=="select" else
                                   [sample(root,"label-holdout",i) for i in range(COUNT)])
            if fold=="holdout":
                assert not unique.intersection(batch["keys"])
                unique.update(batch["keys"])
            assert all(r.get("verified") and r["proof"]["sha256"] and r["policy"]=="P-H" and
                       r["key"]==batch["keys"][r["i"]] and r["terminal"]["hp"]==r["hp"] for r in batch["rows"])
            grouped=group(batch["rows"],"candidate")
            assert set(grouped)==set(ids)
            for candidate in retain:
                rows=grouped[candidate["id"]]
                assert [r["i"] for r in rows]==list(range(COUNT))
                assert all([a[1] for a in r["actions"][:len(candidate["path"])]]==candidate["path"] for r in rows)
            folds[fold]=grouped
        assert all(record["paired_ph"])
        record.update(keys=short["keys"], short=by_policy, full=folds,
                      retained_order=list(record["retained"]), draws=COUNT)
        records.append(record)
    assert not roots
    return records, dict(roots=len(records),unique_keys=len(unique),short=len(records)*96,
                         full=sum(len(r["full"]["holdout"])*32 for r in records))


def evidence(records,policy,dose,position=0,margin=1, *, detail=True):
    output=[]
    for r in records:
        best=r["retained_order"][0]
        d=r["retained"][best]
        quotes=[x["quote"] for x in r["short"][policy][position:position+dose]]
        assert len(quotes)==dose
        f=fmean(quotes)
        qualified=d["eligible"] or not any(x["eligible"] for x in r["retained"].values())
        switch=qualified and d["score"]-f>margin
        labels=r["full"]["holdout"]
        af,bd=labels["F"],labels[best]
        true_f=fmean(a["hp"] for a in af)
        true_d=fmean(a["hp"] for a in bd)
        rescued=sum(not a["terminal"]["win"] and b["terminal"]["win"] for a,b in zip(af,bd)) if switch else 0
        added=sum(a["terminal"]["win"] and not b["terminal"]["win"] for a,b in zip(af,bd)) if switch else 0
        choose=best if switch else "F"
        mean_hp={key:fmean(x["hp"] for x in v) for key,v in labels.items()}
        output.append(dict(id=r["id"],seed=r["seed"],room=r["room"],
                      mechanism=r["barrier"]["event"]+"/"+r["barrier"]["binding"]["kind"],
                      switch=switch, gain=true_d-true_f if switch else 0., rescued=rescued, added=added,
                      true_d_gain=true_d-true_f, f_error=f-true_f,
                      fd_error=(f-d["score"])-(true_f-true_d),selected=choose,
                      best=mean_hp[choose]==max(mean_hp.values())))
    def summarize(rows):
        return dict(gain=clustered([(r["seed"],r["gain"]) for r in rows]),
                    switched=sum(r["switch"] for r in rows),best=sum(r["best"] for r in rows),
                    rescued=sum(r["rescued"] for r in rows),added=sum(r["added"] for r in rows),
                    F=error(r["f_error"] for r in rows),F_minus_D=error(r["fd_error"] for r in rows))
    obj=summarize(output)
    if detail:
        obj.update(rows=output,rooms={k:summarize(v) for k,v in sorted(group(output,"room").items())},
                   mechanisms={k:summarize(v) for k,v in sorted(group(output,"mechanism").items())})
    return obj


def compare(a,b):
    left={r["id"]:r for r in a["rows"]}
    right={r["id"]:r for r in b["rows"]}
    assert set(left)==set(right)
    cross=list(zip(left.values(),(right[k] for k in left)))
    subsets={label:[(x,y) for x,y in cross if pred(x,y)] for label,pred in {
        "both":lambda x,y:x["switch"] and y["switch"],"K1_only":lambda x,y:x["switch"] and not y["switch"],
        "K_only":lambda x,y:y["switch"] and not x["switch"],"neither":lambda x,y:not x["switch"] and not y["switch"]
    }.items()}
    return dict(delta=clustered([(x["seed"],x["gain"]-y["gain"]) for x,y in cross]),
                groups={k:dict(n=len(v),K1_minus_K=clustered([(x["seed"],x["gain"]-y["gain"]) for x,y in v]),
                               true_D_minus_F=clustered([(x["seed"],x["true_d_gain"]) for x,y in v]),
                               ids=[x["id"] for x,_ in v])
                        for k,v in subsets.items()})


def lock_policy(dev):
    eligible=lambda r:rank("development-world-split",r["seed"])[0]<128
    calibration=[r for r in dev if eligible(r)]
    validation=[r for r in dev if not eligible(r)]
    cmp={}
    for group_, subset in (("calibration",calibration),("validation",validation)):
        cmp[group_]=[evidence(subset,"P-A",k) for k in (1,2)]
    cal1,cal2=cmp["calibration"]
    one,two=cmp["validation"]
    selected=(cal1["gain"]["mean"]>=cal2["gain"]["mean"]-.05 and
              one["gain"]["ci"][0]>0 and all(one["rooms"][k]["gain"]["mean"]>=0 for k in ("Elite","Boss"))
              and one["rescued"]-one["added"]>=two["rescued"]-two["added"])
    config=dict(k=1 if selected else 2,margin=1,policy="P-A",data=cmp,
                rule="CHANCE-1 contract, original 58/70 world split, fixed margin",
                contracts={k:sha(PREVIOUS/k) for k in ("development-run.json","online-gate.json")})
    save(OUT/"combination-lock.json",config)
    return config


def main():
    dev,v=load_panel("development")
    lock=lock_policy(dev)
    print("Historical Dev verified",v,"locked K",lock["k"],flush=True)
    opened,w=load_panel("independent")
    result={}
    for name,records,audit in (("development",dev,v),("previous_independent",opened,w)):
        comparisons={p:{str(k):evidence(records,p,k,detail=(p=="P-A")) for k in DOSES} for p in POLICIES}
        dose=comparisons["P-A"]
        result[name]=dict(audit=audit,doses=comparisons,comparison={str(k):compare(dose["1"],dose[str(k)]) for k in DOSES[1:]},
                          positions=[evidence(records,"P-A",1,position=i,detail=False) for i in range(32)])
        print(name,audit,[(k,dose[str(k)]["gain"]["mean"],dose[str(k)]["switched"]) for k in DOSES],flush=True)
    save(OUT/"historical.json",result)


if __name__=="__main__":
    main()
