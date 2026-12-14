"""Online post-panel reads from the immutable receipts. Never inspect a partial result."""
from resume_job import *
from time import sleep
from audit3 import validate_panel,compare


def single(name):
    dest=JOB/f"analysis/{name}.json.gz"
    if not dest.exists():
        with exclusive("verify-"+name):
            if not dest.exists():
                data=validate_panel(name)
                save(dest,data)
                print(name,data["wins"],data["n"],"changes",round(data["means"]["changed"],3),flush=True)
    return read(dest)


def diff(name,ref):
    path=JOB/f"comparisons/{name}-vs-{ref}.json"
    if not path.exists():
        a,b=single(ref),single(name)
        out=compare(a,b)
        conditional=lambda r:[r["wins"],r["n"],r["means"]["act1"],r["means"]["reach2"]]
        save(path,dict(out,left_summary=conditional(a),right_summary=conditional(b)))
    return read(path)


def sweep():
    for path in sorted((JOB/"panels").glob("*/result.json")):
        name=path.parent.name
        if read(path.parent/"plan.json")["spec"]["roots"]:
            continue
        if not (JOB/f"analysis/{name}.json.gz").exists():
            single(name)
        if name.endswith("-legacy"):
            continue
        ref=name.split("-")[0]+"-legacy"
        if (JOB/f"analysis/{ref}.json.gz").exists():
            diff(name,ref)
        if name=="check-sample":
            diff(name,"check-control")


if __name__=="__main__":
    with exclusive("account"):
        while True:
            sweep()
            if "once" in sys.argv or (JOB/"monitor.done").exists() or left()<540:
                break
            sleep(40)
