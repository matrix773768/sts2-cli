"""Independent remeasurement of large apparent movements. Never used for fitting."""
from rp_segments import *
from rp_predict import collect
from rp_eval import deltas


def lock():
    tag="repeat"
    chosen=[]
    directions=[]
    used=set()
    for orig,budget in (("train",3),("new0",1)):
        paths=read(ROOT/orig/"plan.json")["items"]
        links=list(deltas(collect([orig])))
        for sign in (1,-1):
            left=budget
            for edge in sorted(links,key=lambda q:-sign*q["y"]):
                if edge["seed"] in used or sign*edge["y"]<=0:
                    continue
                used.add(edge["seed"])
                row=paths[int(edge["before"].split("/")[1])]
                chosen.append(dict(row,from_route=edge["before"],split=tag))
                directions.append(edge)
                left-=1
                if left==0:
                    break
    path=ROOT/tag/"plan.json"
    print(put(path,dict(items=chosen,dose=8,fold="rp2-independent/movement",identity=STOCK,
        targets=directions,rule="three up and three down in history, one each in early external block; different seed",
        created=now().isoformat(),source=sha(HERE/"rp_segments.py"),code=sha(HERE/"rp_retest.py"),
        frozen=pin(JOB/"learn/locked.json"))),flush=True)


if __name__=="__main__":
    check()
    verify_backend()
    if not (ROOT/"repeat/plan.json").exists():
        lock()
    run_segments("repeat",int(sys.argv[1]))
