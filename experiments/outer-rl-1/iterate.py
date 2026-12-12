"""Budgeted policy improvement and development. Confirmation has a separate entry."""
import time
from orl_job import JOB, END, read, save, pin, exclusive
from cohort import supervise
from fit_contrasts import fit, variant
from orl_measure import aggregate, order


FIRST = [f"wave1-{i}" for i in range(4)]
DEV_SEED = 4201200000
DEV_SIZE = 384


def wall_rate():
    panels = sorted((JOB/"panels").glob("*/result.json"),key=lambda p:p.stat().st_mtime)
    panels = [read(p) for p in panels if not p.parent.name.startswith(("parity","pilot"))][-4:]
    return max(.38,sum(r["wall_s"] for r in panels)/max(1,sum(r["full"] for r in panels)))


def available():
    # Leave a minimum 25 min for process drain, audits, reporting and local commit.
    seconds = END.timestamp()-time.time()-1500
    return int(seconds/max(.32,wall_rate()*1.12))


def development(model):
    name = "dev-"+model
    official = model=="legacy"
    supervise(name,DEV_SEED,DEV_SIZE,"legacy" if official else "eval",None if official else model)
    _,stats = aggregate(name)
    return stats


def published():
    return {p.stem[4:]:read(p)["stats"] for p in sorted((JOB/"analysis").glob("dev-*.json"))}


def best(names=None):
    stats = published()
    allowed = names or [n for n in stats if n!="legacy"]
    return max(sorted(allowed),key=lambda n:order(stats[n]))


def affordable(worlds,reserve=4096):
    return available()>=worlds+reserve


def path_model():
    # Optimize over complete paths using only the game's publicly displayed graph.
    profile = {"1":dict(RestSite=1.4,Unknown=.2,Monster=.65,Elite=.22,Shop=-.15),
               "2":dict(RestSite=1.8,Unknown=.35,Monster=.13,Elite=-2.1,Shop=.1),
               "discount":.94,"heal":2.0,"danger":3.,"shop":1.2}
    variant("joint","path",scope=["route"],path=profile,margin={"route":.05})


def train_again(parent,blocks,width=1):
    panels = []
    for i in range(blocks):
        name = f"wave2-{i}"
        if not (JOB/"panels"/name/"plan.json").exists() and not affordable(1100+2*DEV_SIZE):
            break
        supervise(name,4201020000+i*192,192,model=parent,roots=("route","card"),depth=9,width=width)
        panels.append(name)
    if not panels:
        return
    fit(FIRST+panels,"updated",targets=(1.,.15,.08,.06))
    variant("updated","updated-route",scope=["route"])
    development("updated")
    if affordable(DEV_SIZE):
        development("updated-route")


def main():
    while not (JOB/"panels"/FIRST[-1]/"result.json").exists():
        if time.time()>END.timestamp()-1800 or (JOB/"halt.json").exists():
            raise TimeoutError("first wave")
        time.sleep(20)
    if not (JOB/"models/joint.json").exists():
        fit(FIRST,"joint")
    variant("joint","route",scope=["route"])
    development("legacy")
    development("joint")
    development("route")
    if order(published()[best()])[0] < .8*DEV_SIZE:
        path_model()
        for tag in ("path","logged"):
            if (JOB/"models"/(tag+".json")).exists() and affordable(DEV_SIZE,2048):
                development(tag)
        if affordable(DEV_SIZE,2048):
            variant("joint","camp",scope=["rest"],upgrade_at={"1":.62,"2":.75})
            development("camp")
        if "logged" in published() and "path" in published() and affordable(DEV_SIZE):
            route = best(["route","path"])
            base = read(JOB/"models"/(route+".json"))
            logged = read(JOB/"models/logged.json")
            variant(route,"combined",scope=["route","card","rest"],
                    weights=dict(base["weights"],card=logged["weights"]["card"]),
                    margin=dict(base["margin"],card=.065,rest=.04),
                    upgrade_at={"1":.65,"2":.75},card_source=pin(JOB/"models/logged.json"))
            development("combined")
        lock = JOB/"second-parent.json"
        if not lock.exists():
            save(lock,dict(parent=best(),scores={k:order(v) for k,v in published().items()},
                           available=available()))
        parent = read(lock)["parent"]
        train_again(parent,4)
    snapshot = {k:order(v) for k,v in published().items()}
    print("development",snapshot,"remaining",available(),flush=True)
    save(JOB/"development.json",dict(scores=snapshot,best=best(),remaining=available()))


if __name__=="__main__":
    with exclusive("iterate"):
        main()
