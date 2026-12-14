"""Same-dose natural development, interrupted only between arms for the confirmation reserve."""
from resume_job import *
from next_stage import panel,bank,pace,reserve,path,camp,dev,train,rules,m3
from time import sleep

FIRST_SEED=3181000000


def entries():
    fit="extended" if (JOB/"pair-dose.json").exists() else "prior"
    b=bank()
    arms={"legacy":None,"direct":b["direct"],"horizon":b["horizon"],
          "road2":b["road2"],"gate":b["gate"],"skiproute":b["skiproute"]}
    # Compare matching end-based vs mixed targets with identical gates.
    for name,obj in [("finalskip","win"),("mixedskip","horizon")]:
        arms[name]=rules(card=dict(path(fit,obj,margin=.018),veto=True),
                         route=path(fit,obj,margin=.015),rest=path(fit,obj,margin=.015))
    for n in ("adaptive","late","route","robust","camp","safety","skip","reorder","separate"):
        arms[n]=b[n]
    return arms


def screen():
    from confirm import estimate
    path=JOB/"screen-plan.json"
    arms=entries()
    if not path.exists():
        cost=estimate()
        # Leave at least as many games for the primary comparison as for the
        # two individual credit readouts; shrink the exploratory panels first.
        available=(left()-1280)/cost
        primary=4096 if available>7100 else (3072 if available>5050 else 2048)
        budget=available-primary
        count=1024 if budget>10800 else (768 if budget>7100 else (512 if budget>=1791 else 320))
        count_arms=max(0,min(len(arms),int(budget//(count+75))))
        if count_arms<3 and left()>3800:
            count,count_arms=256,3
        if count_arms<2:
            print("reserve",left(),flush=True)
            return
        save(path,dict(first=FIRST_SEED,n=count,order=list(arms)[:count_arms],when=now().isoformat(),
                       pace=cost,left=left(),arms=arms,primary=primary))
    plan=read(path)
    assert plan["arms"]==arms
    for label in plan["order"]:
        name="screen-"+label
        if label not in ("legacy","direct","horizon") and not (JOB/f"panels/{name}/result.json").exists() and left()<1280+(plan["primary"]+plan["n"]+55)*estimate():
            print("reserve",name,left(),flush=True)
            return
        panel(name,plan["first"],plan["n"],arms[label])


if __name__=="__main__":
    active()
    with exclusive("sequence"):
        screen()
