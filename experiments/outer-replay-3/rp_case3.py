"""Post-selection historical example. One real lineage, no counterfactual edits to the deck."""
from rp_features3 import mean,tail
from rp_summary3 import distribution
from rp_learning3 import pairs,steps


def survival(item):
    reached=[r for r in item["rows"] if len(r["bouts"])==2]
    groups={}
    for key,subset in [
          ("all",reached),
          ("tail",[r for r in reached if tail(r["bouts"][1]["entry"])]),
          ("spent",[r for r in reached if not tail(r["bouts"][1]["entry"])])]:
        groups[key]=dict(n=len(subset),wins=sum(q["win"] for q in subset),
            hp=distribution([q["bouts"][1]["mark"]["hp"] for q in subset]),
            bottles=sum(len(q["bouts"][1]["entry"]["potions"]) for q in subset),
            progress=mean(q["bouts"][1]["mark"]["z"] for q in subset))
    return dict(metrics=item["metrics"],subgroups=groups)


def compare(owners,blind,first,extra):
    label="H-1813772708"
    path=owners[label]["rows"]
    panel={v["entry"]["index"]:v for v in first["folds"]["witness"][label].values()}
    test={v["entry"]["index"]:v for v in extra["folds"]["contrast"][label].values()}
    chain=[]
    for i,t in sorted(panel.items()):
        x=path[i]
        p=x["origin"]
        chain.append(dict(index=i,origin=p,depth=x["lineage"]["depth"],dip=x["lineage"]["regress"],
              back=x["back"],fixed=x["status"],cpu=x["cpu"],public=x["public"],assay=survival(t),
              movement=steps(path[p],x) if p is not None else None,
              matched=pairs(panel[p]["rows"],t["rows"]) if p in panel else None))
    confirm=blind["folds"]["confirm"]
    a,b=[next(iter(confirm[k+"-1813772708"].values())) for k in "HR"]
    assert a["entry"]["index"]==113 and b["entry"]["index"]==1
    assert path[1]["entrance"]==owners["R-1813772708"]["rows"][1]["entrance"]
    return dict(lineage=chain,screened=dict(H=survival(a),R=survival(b),R_to_H=pairs(b["rows"],a["rows"])),
                contrast=dict(parent=survival(test[88]),child=survival(test[113]),
                              difference=pairs(test[88]["rows"],test[113]["rows"])))
