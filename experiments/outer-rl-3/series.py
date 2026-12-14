"""Run serially under the unchanged FULL supervisor. Immutable panel specifications."""
from night import *
from time import sleep
import cohort

def put(name,policy):
    path=JOB/f"models/{name}.json"
    if not path.exists():
        save(path,policy)
    assert read(path)==policy
    return name

def rule(fit,target="path",margin=.025,ridge=240,acts=(1,2),**kwargs):
    return dict(fit=pin(JOB/f"learn/{fit}.json"),target=target,margin=margin,
                ridge=ridge,acts=list(acts),**kwargs)


def policy(rules,domain="det"):
    return dict(method="effects",rules=rules,sampling_domain=domain)

def deployment(fit):
    card=rule(fit)
    route=rule(fit,margin=.012)
    camp=rule(fit,margin=.0)
    smith=rule(fit,margin=.012)
    strategic={"route":route,"rest":camp}
    mixed=dict(strategic,card=card)
    return {
        "legacy":None,
        "route":policy({"route":route}),
        "camp":policy({"rest":camp}),
        "path":policy(strategic),
        "card":policy({"card":card}),
        "bold":policy({"card":rule(fit,margin=0.)}),
        "win":policy({"card":rule(fit,"win",.02)}),
        "late":policy({"card":rule(fit,"long",.015,acts=(2,))}),
        "mixed":policy(mixed),
        "smith":policy(dict(mixed,smith=smith)),
        "range":policy({k:rule(fit,"long",m,60) for k,m in (("card",.035),("rest",.015),("route",.02))})
    }

def register(tag,start,n,policies):
    data=dict(first=start,count=n,arms=list(policies),models={})
    for label,p in policies.items():
        if p:
            model=put(tag+"-"+label,p)
            data["models"][label]=pin(JOB/f"models/{model}.json")
    lock=JOB/f"plans/{tag}.json"
    if not lock.exists():
        save(lock,dict(plan=data,when=now().isoformat()))
    assert read(lock)["plan"]==data
    return data


def run(tag,start,n,policies,reserve):
    active()
    verify_backend()
    spec=register(tag,start,n,policies)
    for label in spec["arms"]:
        name=tag+"-"+label
        m=spec["models"].get(label)
        if m:
            assert open_pin(m)==JOB/f"models/{name}.json"
        if not (JOB/f"panels/{name}/result.json").exists():
            active()
            if left()<reserve:
                print("reserve",tag,left())
                return False
        cohort.supervise(name,start,n,"eval" if m else "legacy",name if m else None)
    return True


def wait_for(path):
    while not path.exists():
        active()
        sleep(40)


def main():
    wait_for(JOB/"panels/check-sample/result.json")
    wait_for(JOB/"learn/all.json")
    models=deployment("all")
    run("smoke",3170200000,64,{"all":models["smith"]},9400)
    run("dev",3170300000,768,models,10800)

if __name__=="__main__":
    with exclusive("development"):
        main()
