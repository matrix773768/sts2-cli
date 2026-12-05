"""Measure confirmed policies without the diagnostic reference-forward overhead."""
from assess import compile_rows,executed,stage_file
from engine_eval import new_entries
from learn_paths import OUT,read,save,seal


def run():
    admission=read(OUT/"confirmation-admission.json")
    entries,panel=new_entries("confirm-hard")
    variants={}
    for candidate in admission["qualified"]:
        name=candidate["name"]
        readout={s:read(stage_file(s,name+"-metrics"))["metrics"][r] for s,r in
                    (("confirm-hard","Hard"),("confirm-natural","Ordinary"))}
        h,n=readout["confirm-hard"],readout["confirm-natural"]
        if h["ci95"][0]>0 and h["outcome"]["rescued"]>=h["outcome"]["new_deaths"] and n["mean"]>=-.25 and not h["pending"] and not n["pending"]:
            variants[name]=candidate
    if not variants:
        return
    order={}
    for name,val in variants.items():
        baseline=val["budget"]
        order[name]=[[baseline,name],[name,baseline]]
    seal(OUT/"pure-timing-policy.json",dict(panel=panel,mode="same verified tapes without diagnostic reference forward",
                                          rows=len(entries),order=order))
    results={}
    for candidate,cfg in variants.items():
        budget=cfg["budget"]
        points=[]
        for rep,names in enumerate(order[candidate]):
            for arm in names:
                weight=cfg["weight"] if arm==candidate else None
                ref=compile_rows(read(stage_file("confirm-hard",arm))["files"])[0]
                q=executed(f"pure-{candidate}-{rep}",arm,entries,panel,budget,weight,False)
                sample=compile_rows(q["files"])[0]
                assert set(ref)==set(sample) and len(ref)==len(entries)
                for k,r in sample.items():
                    stable=lambda y:{a:b for a,b in y.items() if a not in ("cost","clock","menus")}
                    assert stable(r)==stable(ref[k]),k
                points.append(dict(name=arm,rep=rep,**q["timing"],rows=len(sample)))
        results[candidate]=points
    save(OUT/"pure-timing.json",dict(panel=panel,entries=len(entries),rows=results))


if __name__=="__main__":
    run()
