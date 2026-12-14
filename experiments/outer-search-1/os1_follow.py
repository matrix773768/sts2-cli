"""Completion-driven recheck; never start a simulation."""
from os1_run import *
from collections import Counter


def rows(label):
    return {r['seed']:r for r in read(JOB/'audits'/(label+'.json.gz'))['rows']}


def report(label,base):
    runs=rows(label)
    ref=rows(base)
    matched=[(x,ref[k]) for k,x in runs.items() if x['ok'] and ref[k]['ok']]
    counts=Counter()
    for x,y in matched:
        counts.update(w=x['win'],legacy=y['win'],gain=int(x['win']>y['win']),loss=int(x['win']<y['win']),
            reach=x['reach'],act1=x['act1'],overrides=x["overrides"],switched=int(x['overrides']>0),
            skip=x["skips"],deck=x["deck"])
    print(label,len(matched),dict(counts),flush=True)


def wait_for(name):
    while not (home(name)/"result.json").exists():
        active()
        if list(home(name).glob("*.failure.json")):
            raise RuntimeError(name)
        time.sleep(25)
    if not (JOB/'audits'/(name+'.json.gz')).exists():
        job("os1_audit",[name],"audit-"+name)


if __name__=="__main__":
    for label in sys.argv[1:]:
        wait_for(label)
        report(label,sys.argv[1])
