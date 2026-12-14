"""Secondary replication for scope changes. Independent of the final main test."""
from resume_job import *
from anatomy import stages
from variants import panel


def register():
    route=read(JOB/"route-plan.json")["plan"]
    model=stages(.10,[2])
    assert read(JOB/"models/check-late10.json")==model
    p=dict(first=route["first"],n=route["n"],reference=route["reference"],
           models={"repeat-road":route["model"],"repeat-late":model})
    lock=JOB/"scope-plan.json"
    if not lock.exists():
        assert not (JOB/"panels/repeat-legacy").exists()
        save(lock,dict(when=now().isoformat(),plan=p))
    assert read(lock)["plan"]==p
    return p


def run():
    p=register()
    with exclusive("sequence"):
        for name,model in p["models"].items():
            panel(name,p["first"],p["n"],model)


if __name__=="__main__":
    if "run" in sys.argv:
        run()
    else:
        register()
