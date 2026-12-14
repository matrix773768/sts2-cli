"""Guarded matched forks and natural dev panels. Different seed ranges for each purpose."""
from resume_job import *
from variants import panel,variants,rules,m3,camp,path
from credit_fit import fit,PAST
from pairs import harvest
from time import sleep
import statistics


def pace():
    # Conservative wall seconds per resolved-or-unresolved attempt, including pool startup.
    blocks=[read(p) for p in (JOB/"panels").glob("*/result.json") if p.parent.name.startswith("check-") and p.parent.name!="check-legacy"]
    if not blocks:
        return 1.5
    samples=sorted(d["wall_s"]/d["families"] for d in blocks)
    return max(.44,statistics.median(samples)*1.14,samples[-1]*.92)


def reserve():
    return 1600+4096*pace()


def dev(tag,config,forced=False):
    name="check-"+tag
    if not (JOB/f"panels/{name}/result.json").exists() and not forced and left()<reserve()+1152*pace():
        print("reserved",tag,round(left()),flush=True)
        return False
    panel(name,3170100000,1024,config)
    return True


def forks(tag,start,n):
    policy=rules(rest=camp())
    policy.update(targeted=True,checkpoint=read(JOB/"models/M3.json")["checkpoint"])
    panel(tag,start,n,policy,roots=("route","card","rest"),depth=11,width=1)
    return harvest(tag)


def train():
    # New training roots are disjoint from the original 1024 development games.
    pilot=forks("branch0",3180100000,32)
    assert all(pilot["rows"].get(k,0)>0 for k in ("card","rest","route"))
    waves=["branch0"]
    for i in range(1,4):
        tag="branch"+str(i)
        if not (JOB/f"panels/{tag}/result.json").exists() and left()<reserve()+pace()*(1536+5*1024):
            break
        forks(tag,3180100000+i*10000,256)
        waves.append(tag)
    fit(PAST+waves,"extended")
    fixed(JOB/"pair-dose.json",dict(waves=waves))


def bank():
    fit="extended" if (JOB/"pair-dose.json").exists() else "prior"
    bank=variants(fit)
    bank["resolve"]=rules(card=m3(),route=m3(),smith=m3(),rest=m3(tie_safe=True))
    bank["skip"]=rules(card=dict(path(fit,"horizon",margin=.018),veto=True))
    bank["road2"]=rules(route=m3(acts=[2]))
    bank["gate"]=rules(route=m3(acts=[2]),rest=camp(.72,.82))
    bank["skiproute"]=rules(card=dict(path(fit,"horizon",margin=.018),veto=True),
        route=path(fit,"horizon",margin=.018,sigma=.25),rest=camp(.72,.82))
    return bank


def main(args):
    active()
    assert read(JOB/"unit.json")["invalid_prefix"]==1
    if args==["train"]:
        train()
        return
    if args==["pilot"]:
        forks("branch0",3180100000,32)
        return
    for label in args:
        if not dev(label,bank()[label]):
            break


if __name__=="__main__":
    with exclusive("sequence"):
        main(sys.argv[1:])
