"""Freeze selection from development before opening a shared independent panel."""
from datetime import datetime
from argparse import ArgumentParser
import time

from orl_job import JOB, END, save, read, pin, exclusive
from fit_contrasts import variant
from iterate import published, best, development, wall_rate, DEV_SIZE
from cohort import supervise
from orl_measure import order, aggregate, write
from rl_metrics import paired


def remaining():
    return END.timestamp()-time.time()


def profiles():
    # Secondary comparisons motivated by Act I attrition and Act II route effects.
    parent = "updated" if (JOB/"models/updated.json").exists() else "joint"
    variant(parent,"late",scope=["route","rest"],route_acts=[2],
            margin=dict(route=.035,rest=.04),upgrade_at={"1":.76,"2":.75})
    variant("path","path-camp",scope=["route","rest"],margin=dict(route=.05,rest=.04),
            upgrade_at={"1":.73,"2":.69})
    profile = dict(Inflame=1.75,DemonFormCard=1.35,PommelStrike=1.06,Offering=1.48,
        BattleTrance=1.43,Anger=1.17,IronWave=.97,Uppercut=1.02,PerfectedStrike=.45,
        ShrugItOff=1.16,FlameBarrierCard=1.1,Feed=1.35,Armaments=.93,Whirlwind=.98,
        TwinStrike=.82,Thunderclap=.75,SwordBoomerang=.88,Headbutt=.86,TrueGrit=.83,
        BurningPact=.9,RageCard=1.,BloodWall=.95,Unrelenting=1.06,SetupStrikeCard=.93)
    variant("camp","deck",scope=["card","rest"],deck_plan=profile,margin=dict(card=.23,rest=.04),
            upgrade_at={"1":.73,"2":.75})
    return ["late","path-camp","deck"]


def choose(max_extra):
    decision = JOB/"selection.json"
    if decision.exists():
        return read(decision)
    assert (JOB/"development.json").exists()
    # Recheck run time before every optional comparison.
    for model in profiles()[:max_extra]:
        if remaining() < 1550 + (DEV_SIZE+3*1536)*wall_rate()*1.12:
            break
        development(model)
    scores = published()
    primary = [name for name in scores if name in ("joint","route","updated","updated-route","late")]
    alternative = [name for name in scores if name not in primary+["legacy"]]
    candidates = [best(primary)]
    if alternative:
        candidates.append(best(alternative))
    winner = best()
    assert winner in candidates
    rate = wall_rate()
    budget = (remaining()-1350)/(1.09*rate)
    if budget<3*1024:
        candidates = [winner]
    n = max(128,min(4096,int(budget/(1+len(candidates))//128)*128))
    assert (len(candidates)+1)*n<=budget
    design = dict(first=4201400000,n=n,primary=winner,arms=["legacy",*candidates],
                  models={k:pin(JOB/"models"/(k+".json")) for k in candidates},
                  scores={k:list(order(v)) for k,v in scores.items()},wall_per_world=rate,
                  seconds_left=remaining(),time=datetime.now(END.tzinfo).isoformat())
    assert not list((JOB/"panels").glob("confirm-*"))
    save(decision,design)
    print("locked",design,flush=True)
    return design


def main(max_extra):
    lock = choose(max_extra)
    for arm in lock["arms"]:
        name = "confirm-"+arm
        if arm!="legacy":
            assert pin(JOB/"models"/(arm+".json"))==lock["models"][arm]
        supervise(name,lock["first"],lock["n"],"legacy" if arm=="legacy" else "eval",
                  None if arm=="legacy" else arm)
    left,ref = aggregate("confirm-legacy")
    comparisons = {}
    for arm in lock["arms"][1:]:
        right,stats = aggregate("confirm-"+arm)
        comparisons[arm] = paired(left,right)
    write(JOB/"final-paired.json",comparisons)


if __name__=="__main__":
    cli = ArgumentParser()
    cli.add_argument("--max-extra",type=int,default=3)
    with exclusive("finalists"):
        main(cli.parse_args().max_extra)
