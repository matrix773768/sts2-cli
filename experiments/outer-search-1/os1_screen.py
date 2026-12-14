"""Predeclare common development assignments; retain unfavorable policies."""
from os1_run import *
from os1_fit import table

DEV=3250100000


def stage(tag):
    if tag=="early":
        arms=[("blend",table(tag,"blend",0.,.015)),("thin",table(tag,"blend",.017,.012)),
              ("open",table(tag,"blend",0.,0.)),("pick",table(tag,"pick",.006,.015))]
        n=768
    else:
        raise ValueError(tag)
    labels=[]
    for suffix,p in arms:
        name="dev-"+tag+"-"+suffix
        plan(name,DEV,n,p)
        labels.append(name)
    fixed(JOB/"stages"/(tag+".json"),dict(plans=[pin(home(name)/"plan.json") for name in labels],reference=pin(home("dev-raw")/"plan.json")))
    return labels


def sequence(labels):
    for name in labels:
        run(name)


if __name__=="__main__":
    if sys.argv[1]=="after":
        while not (home(sys.argv[2])/"result.json").exists():
            active()
            assert not list(home(sys.argv[2]).glob("*.failure.json"))
            time.sleep(15)
        sequence(sys.argv[3:])
    else:
        print(stage(sys.argv[1]))
