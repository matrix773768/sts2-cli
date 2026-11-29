"""Summaries retain every seed, root, missing candidate sample, and failure reason."""
from collections import Counter
import gzip
import json
from pathlib import Path
import numpy as np

E=Path(__file__).resolve().parent/"evidence"
def rows(name):
    return list(map(json.loads,gzip.open(E/name)))
def avg(xs):
    return float(np.mean(xs)) if len(xs) else None
def paired(d):
    d=np.array(d,dtype=float)
    rng=np.random.default_rng(3943)
    return [d.mean(),*np.quantile(d[rng.integers(0,len(d),size=(10000,len(d)))].mean(axis=1),[.025,.975])]
def search(notes):
    asks=[n for n in notes if "mode" in n]
    weighted=[v for n in asks for v in n.get("samples",{}).values()]
    rechecks=[n for n in asks if "reevaluation" in n]
    bias=[]
    for n in rechecks:
        pair=n["reevaluation"];a,b=pair.keys()
        if None not in pair[a]+pair[b]:
            bias.append(avg(n["samples"][b])-avg(n["samples"][a])-avg(pair[b])+avg(pair[a]))
    return dict(actions=len(notes),supported=sum(not n["reason"].startswith("belief/") for n in notes),
                roots_queried=len(asks),mode=Counter(n["mode"] for n in asks),
                interventions=sum(n["ref"]!=n["i"] for n in notes),
                reasons=Counter(n["reason"] for n in notes),candidate_count=len(weighted),
                complete=sum(None not in v for v in weighted),unresolved_samples=sum(v.count(None) for v in weighted),
                samples=sum(map(len,weighted)),rechecks=len(rechecks),selection_minus_recheck=avg(bias),
                search_seconds=sum(n["wall"] for n in asks),mean_search_seconds=avg([n["wall"] for n in asks]))

def runstats(rs):
    bs=[b for r in rs for b in r["battles"]];notes=[n for r in rs for n in r["notes"]]
    wall=sum(r["wall"] for r in rs)
    acts={}
    for act in (1,2,3):
        battles=[b for b in bs if b["act"]==act];boss=[b for b in battles if b["room"]=="Boss"]
        acts[act]=dict(reached=sum(r["final"]["act"]>=act for r in rs),boss=len(boss),
                       boss_wins=sum(b["status"]=="Victory" for b in boss),battles=len(battles),
                       builds=len({str(sorted(b["deck"])) for b in battles}),roots_per_min=60*len(battles)/wall,
                       net_loss=avg([b["hp"]-b["end"] for b in battles if b["status"] in ("Victory","Death")]))
    return dict(n=len(rs),status=Counter(r["status"] for r in rs),acts=acts,mean_floor=avg([r["final"]["floor"] for r in rs]),
                roots=len(bs),root_status=Counter(str(b["support"]) for b in bs),wall=wall,sec_per_run=wall/len(rs),
                drinks=sum(sum(r["drinks"].values()) for r in rs),gains=sum(sum(r["gains"].values()) for r in rs),
                final_resources={k:avg([len(r["final"][k]) if isinstance(r["final"][k],list) else r["final"][k] for r in rs])
                                 for k in ("hp","max_hp","gold","potions","relics","deck")},
                fights_searched=sum(len({n["battle"] for n in r["notes"] if "samples" in n}) for r in rs),
                fights_intervened=sum(len({n["battle"] for n in r["notes"] if n["ref"]!=n["i"]}) for r in rs),
                runs_intervened=sum(any(n["ref"]!=n["i"] for n in r["notes"]) for r in rs),search=search(notes))

def main():
    summary={}
    for stage in ("dev","confirm"):
        arms=["g2","v2"]+(["l0","guide"] if stage=="dev" else [])
        rs={arm:rows(f"{'dev-final' if stage=='dev' and arm in ('v2','l0') else stage}-{arm}.jsonl.gz") for arm in arms}
        g=rs["g2"];v=rs["v2"]
        assert len(g)==len(v)==(32 if stage=="dev" else 64)
        assert all((a["seed"],a["battles"][0]["board_sha"])==(b["seed"],b["battles"][0]["board_sha"]) for a,b in zip(g,v))
        def diff(fn):return paired([fn(b)-fn(a) for a,b in zip(g,v)])
        summary[stage]=dict(arms={arm:runstats(r) for arm,r in rs.items()},
                            paired_floor=diff(lambda r:r["final"]["floor"]),paired_act2=diff(lambda r:int(r["final"]["act"]>=2)),
                            paired_clear=diff(lambda r:int(r["status"]=="Victory")),paired_boss1=diff(lambda r:int(any(b["act"]==1 and b["room"]=="Boss" and b["status"]=="Victory" for b in r["battles"]))))
    nat={}
    for arm in ["g2","guide","l0","v2","v2-k32"]:
        rs=rows(f"natural-{arm}.gz")
        notes=[n for r in rs for n in r["notes"]]
        nat[arm]=dict(n=len(rs),outcomes=Counter(r["status"] for r in rs),roots_supported=sum("Ok" in r["support"] for r in rs),
                      searched=sum(any("samples" in n for n in r["notes"]) for r in rs),
                      roots_intervened=sum(any(n["i"]!=n["ref"] for n in r["notes"]) for r in rs),
                      loss=avg([r["root"]["hp"]-r["end"] for r in rs]),seconds=sum(r["combat_s"] for r in rs),search=search(notes))
    summary["natural"]=nat
    g=rows("natural-g2.gz");v=rows("natural-v2.gz")
    assert all(a["root"]["board_sha"]==b["root"]["board_sha"] for a,b in zip(g,v))
    # Two battles share each donor seed. Bootstrap donor-mean HP differences.
    summary["natural_paired_hp"]=paired(np.array([b["end"]-a["end"] for a,b in zip(g,v)]).reshape(32,2).mean(axis=1))
    summary["natural_encounters"]=len({tuple(a["root"]["enemies"]) for a in g})
    summary["natural_with_potions"]=sum(bool(a["root"]["potions"]) for a in g)
    summary["panels"]={}
    for panel in ("6a","6b2"):
        tab={}
        for arm in ("g2","v2","guide","l0"):
            rs=json.load(gzip.open(E/f"panel-{panel}-{arm}.gz"))
            tab[arm]=dict(n=len(rs),outcomes=Counter(r["status"] for r in rs),searched=sum(bool(r["notes"]) for r in rs),
                          interventions=sum(n["ref"]!=n["i"] for r in rs for n in r["notes"]),
                          support=Counter(str(r["support"]) for r in rs),mean_hp=avg([r["end"] for r in rs if r["terminal"]]))
        summary["panels"][panel]=tab
    (E/"analysis.json").write_text(json.dumps(summary,indent=1,allow_nan=False))
if __name__=="__main__":main()

