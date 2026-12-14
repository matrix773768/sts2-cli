"""Lock the exploratory route-only intervention before seeing replication outcomes."""
from resume_job import *
from variants import rules,m3,panel
from account import diff


def run():
    plan=read(JOB/"repeat-plan.json")["plan"]
    model=rules(route=m3(.1))
    path=JOB/"route-plan.json"
    assert model==read(JOB/"models/check-road10.json")
    cfg=dict(first=plan["first"],n=plan["count"],reference="repeat-legacy",name="repeat-road",
             model=model,reason="exploratory route-only decomposition, alpha=.10")
    if not path.exists():
        assert not (JOB/"panels/repeat-legacy").exists()
        save(path,dict(plan=cfg,when=now().isoformat()))
    assert read(path)["plan"]==cfg
    if "run" in sys.argv:
        with exclusive("sequence"):
            panel(cfg["name"],cfg["first"],cfg["n"],model)


if __name__=="__main__":
    run()
