"""Separate diagnostic summaries for targeted case repeats and optional end-to-end branch."""
from domain4 import *
from rp_publish3 import pack_chain,write
from rp_summary3 import pair,fold,mean
from rp_select3 import stable
from rp_roster4 import cost


def diagnostic():
    steps=pack_chain("steps")
    selected=read(HERE/"results/chains/branch.json.gz")["folds"]["refresh"]["X-1813772708"]
    picked=next(iter(selected.values()))
    for table in steps["folds"]["refresh"].values():
        for v in table.values():
            assert [(t["actor"],t["key"]) for t in v["rows"]]==[(t["actor"],t["key"]) for t in picked["rows"]]
    panel=pack_chain("case")
    groups={}
    for name in panel["cohort"]["subjects"]:
        ss,=panel["folds"]["screen"][name].values()
        cc,=panel["folds"]["confirm"][name].values()
        assert ss["entry"]==cc["entry"]
        groups[name]=dict(index=ss["entry"]["index"],screen=ss["metrics"],confirm=cc["metrics"],
                            stable=stable(ss["metrics"],cc["metrics"]))
    write("mechanism/case.json",dict(groups=groups,total=cost(panel["folds"])))
    print([(k,v["screen"]["wins"],v["confirm"]["wins"]) for k,v in groups.items()])


def endpoint():
    other=pack_chain("endpoint")
    main=read(HERE/"results/chains/main.json.gz")
    owners=read(HERE/"results/main/worlds.json.gz")
    fresh=[]
    same=0
    for x in owners:
        if x["arm"]!="M":
            continue
        label="M-"+str(x["seed"])
        for phase,tests in other["folds"].items():
            for k,v in tests[label].items():
                t=main["folds"][phase][label].get(k)
                if t:
                    assert t["metrics"]==v["metrics"]
                    for l,r in zip(t["rows"],v["rows"],strict=True):
                        assert all(l[j]==r[j] for j in ("origin","tag","key","actor","trace","bouts","win"))
                        same+=1
        result=fold(label,other["folds"])
        assert bool(result)==bool(x["readout"])
        fresh.append(dict(x,arm="E",readout=result))
    tests=[t["readout"] for t in fresh]
    rows=[dict(seed=t["seed"],readout=t["readout"]) for t in fresh]
    summary=dict(n=len(rows),stable=sum(int(z["stable"]) for z in tests if z),
        rates={k:mean(z["confirm"][k] if z else 0 for z in tests) for k in ("p1","p12","z12")},
        first=sum(z["confirm"]["first"] for z in tests if z),wins=sum(z["confirm"]["wins"] for z in tests if z),
        tests=sum(z["confirm"]["n"] for z in tests if z))
    write("main/endpoint.json",dict(worlds=rows,summary=summary,paid=cost(other["folds"]),repeated=same,
        comparisons={a:pair(owners+fresh,"E",a) for a in ("M","H")}))
    print(summary,same)


if __name__=="__main__":
    check()
    if sys.argv[1]=="case":
        diagnostic()
    elif sys.argv[1]=="endpoint":
        endpoint()
    else:
        raise ValueError(sys.argv[1])
