"""Predeclared chronological split: train on the first 768, screen on 768 disjoint starts."""
from os1_stage import *
from os1_follow import wait_for,report


def prepare():
    while not (JOB/"audits/dev-pair-late.json.gz").exists():
        active()
        if list(home("dev-pair-late").glob("*.failure.json")):
            raise RuntimeError("development failed")
        time.sleep(20)
    for tag,module,args in [("bank","os1_bank",["train","v1"]),("feedback","os1_refit",["fit"])]:
        job(module,args,"fit-"+tag)
    freeze(designs("learn"),"learn",768,DEV+768)


def validate():
    from concurrent.futures import ThreadPoolExecutor
    labels=[read(open_pin(item))["spec"]["name"] for item in read(JOB/"stages/learn.json")["plans"]]
    with ThreadPoolExecutor(1) as pool:
        jobs=[]
        for label in labels:
            run(label)
            jobs.append(pool.submit(subprocess.run,[sys.executable,"-u",str(HERE/"os1_follow.py"),"dev-raw",label],check=True))
        for task in jobs:
            task.result()


if __name__=="__main__":
    if not (JOB/"stages/learn.json").exists():
        prepare()
    validate()
