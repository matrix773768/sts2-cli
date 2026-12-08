"""Measure a score-only batch candidate on frozen physical endpoints, outside live inference."""
from collections import Counter
from time import perf_counter_ns, process_time_ns

from paths1 import OUT, PREVIOUS, open_pin, read, runtime_paths, save
from chance_design import rank
from chance_runtime import Runtime
from pipeline import Lane


def quantities(model, cases, batched):
    clock=perf_counter_ns()
    cpu=process_time_ns()
    values=[]
    for c in cases:
        if batched:
            query=dict(c_menu=[dict(end=x) for x in c["ends"]],deck=c["deck"])
            values.append(model.score(query)[1])
        else:
            values.append([model.score(dict(c_menu=[dict(end=x)],deck=c["deck"]))[1][0] for x in c["ends"]])
    return values,dict(wall_ns=perf_counter_ns()-clock,cpu_ns=process_time_ns()-cpu)


def main():
    actor=Runtime(b40=True)
    runtime_paths()
    jb=Lane("O96","compact")
    jb.sc.model.load_state_dict(actor.model)
    refs=read(PREVIOUS/"independent-r2-run.json")["results"]
    rows=[]
    for ref in sorted(refs,key=lambda r:rank("chance1-score-batch",r["path"]))[:144]:
        root=read(open_pin(ref))
        fixed=read(open_pin(root["data"]["menu"]))
        short=read(open_pin(root["data"]["short"]))
        f=[r for r in short["rows"] if r["policy"]=="P-A" and r["i"] in (0,1)]
        assert [r["i"] for r in f]==[0,1] and all(r["verified"] for r in f)
        ends=[r["first_c"]["board"] if "first_c" in r else dict(terminal=True,hp=r["hp"]) for r in f]
        rows.append(dict(id=root["id"],ends=ends,deck=fixed["public"]["deck"],D=fixed["retain"][1]["end"]))
    results={}
    try:
        for name,net in (("JB",jb),("B40",actor.b40)):
            net.clock=Counter()
            quantities(net,rows[:6],False)
            clocks={"scalar":[],"batch":[]}
            samples={}
            for repetition in range(6):
                for batch in (False,True) if repetition%2==0 else (True,False):
                    key="batch" if batch else "scalar"
                    score,elapsed=quantities(net,rows,batch)
                    clocks[key].append(elapsed)
                    if key in samples:
                        assert samples[key]==score
                    samples[key]=score
            differences=[abs(x-y) for a,b in zip(samples["scalar"],samples["batch"],strict=True)
                                   for x,y in zip(a,b,strict=True)]
            flips=[]
            close=[]
            for a,b,r in zip(samples["scalar"],samples["batch"],rows,strict=True):
                d=net.score(dict(c_menu=[dict(end=r["D"])],deck=r["deck"]))[1][0]
                x=d-sum(a)/2
                y=d-sum(b)/2
                if abs(x-1)<.01:
                    close.append(dict(id=r["id"],scalar=x,batch=y))
                if (x>1)!=(y>1):
                    flips.append(dict(id=r["id"],scalar=x,batch=y))
            results[name]=dict(clock=clocks,max_abs_delta=max(differences),nonzero=sum(x!=0 for x in differences),
                               endpoint_n=len(differences),threshold_flips=flips,near=close,
                               exact=not any(differences),deployment="diagnostic only")
            print(name,results[name]["max_abs_delta"],len(flips),flush=True)
    finally:
        actor.close()
    save(OUT/"batch-c-probe.json",dict(cases=len(rows),repetitions=6,results=results,
        scope="exact same archived physical endpoints, no change to actual policies"))
if __name__=="__main__":
    main()
