"""Compare frozen score heads on exactly the same historical physical short endpoints."""
from collections import Counter
from math import isfinite
from statistics import fmean

from paths1 import OUT, PREVIOUS, open_pin, read, runtime_paths, save
from chance_analyze import clustered, error
from chance_runtime import Runtime
from pipeline import Lane


def run():
    runtime=Runtime(b40=True)
    runtime_paths()
    jb=Lane("O96","compact")
    jb.sc.model.load_state_dict(runtime.model)
    models={"JB":jb,"B40":runtime.b40}
    result={}
    try:
        for role,manifest in (("development","development-run.json"),("previous_independent","independent-r2-run.json")):
            rows=[]
            for record in read(PREVIOUS/manifest)["results"]:
                raw=read(open_pin(record))
                pins=raw["data"]
                fixed=read(open_pin(pins["menu"]))
                short=read(open_pin(pins["short"]))
                target=read(open_pin(pins["holdout"]))
                det=fixed["retain"][1]
                deck=fixed["public"]["deck"]
                selected=[x for x in short["rows"] if x["policy"]=="P-A" and x["i"]<2]
                assert len(selected)==2 and all(x["verified"] for x in selected)
                refs={name:fmean(r["hp"] for r in target["rows"] if r["candidate"]==name)
                      for name in ("F",det["id"])}
                values={}
                for family,model in models.items():
                    model.clock=Counter()
                    d=model.score(dict(c_menu=[dict(end=det["end"])],deck=deck))[1][0]
                    f=[]
                    for row in selected:
                        if "terminal" in row:
                            f.append(row["hp"])
                        else:
                            f.append(model.score(dict(c_menu=[dict(end=row["first_c"]["board"])],deck=deck))[1][0])
                    assert all(map(isfinite,[d,*f]))
                    if family=="JB":
                        assert max(abs(x-y["quote"]) for x,y in zip(f,selected,strict=True))<=1e-6
                        assert abs(d-det["score"])<=.00004
                    values[family]=dict(F=f,D=d)
                rows.append(dict(id=raw["id"],seed=raw["seed"],room=raw["room"],values=values,
                                 truth=refs,D=det["id"],keys=[r["key"] for r in selected],
                                 physical=["terminal" if "terminal" in r else "C" for r in selected]))
            result[role]=dict(rows=rows,metrics={family:{
                str(k):dict(F=error(fmean(r["values"][family]["F"][:k])-r["truth"]["F"] for r in rows),
                            F_minus_D=error((fmean(r["values"][family]["F"][:k])-r["values"][family]["D"])-
                                            (r["truth"]["F"]-r["truth"][r["D"]]) for r in rows),
                            gain=clustered([(r["seed"],r["truth"][r["D"]]-r["truth"]["F"] if
                             r["values"][family]["D"]-fmean(r["values"][family]["F"][:k])>1 else 0.) for r in rows]))
                 for k in (1,2)} for family in models})
            print(role,len(rows),result[role]["metrics"],flush=True)
    finally:
        runtime.close()
    save(OUT/"same-endpoints.json",dict(reference="frozen old CHANCE-0 U5313 + J-B O96 terminal holdout",
                                       fixed="F P-A, two historical nested keys and same original J-B D",
                                       results=result))


if __name__=="__main__":
    run()
