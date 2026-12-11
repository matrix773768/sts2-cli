"""Execute predeclared cohorts sequentially and resume completed blocks by receipt."""
from datetime import datetime, timedelta
import subprocess
import sys

from rl_backend import HERE, JOB, read, save, pin
from rl_lock import exclusive


def run(*args):
    remaining=datetime.fromisoformat(read(JOB/"start.json")["deadline"]).timestamp()-datetime.now().timestamp()
    if remaining<=0:
        raise TimeoutError("study deadline")
    subprocess.run([sys.executable,"-B",HERE/args[0],*map(str,args[1:])],check=True,timeout=remaining)


def block(name,mode,first,n,ckpt="init"):
    run("block.py",name,"--mode",mode,"--seed",first,"--count",n,"--ckpt",ckpt)


def train(block_name, arm, name):
    report=JOB/"checkpoints"/(name+".json")
    if report.exists():
        existing=read(report)
        assert existing["block"]==block_name and existing["checkpoint"]==pin(JOB/"checkpoints"/(name+".pt"))
        return
    run("rl_ppo.py",block_name,arm,name)


def main():
    acceptance=read(JOB/"acceptance.json")
    pilot=acceptance["pilot"]
    assert pilot["n"]==pilot["full"]==pilot["resolved"]==64
    plan=dict(generations=4,per_arm_per_generation=1024,dev=128,confirmation=1024,
        sampled_confirmation=128,selection="last jointly completed generation",pilot=pin(JOB/"acceptance.json"),
        pilot_worlds_per_s=64/pilot["wall_s"],pilot_bytes_per_world=pilot["bytes"]/64,
        rounds=[4196010000+i*2000 for i in range(4)],dev_seed=4196030000,
        confirm_seed=4196040000,sampled_seed=4196050000,checkpoint_overlap=False,
        epochs=2,updates_per_generation=256,lr=.0005,value_coefficient=.5,entropy_coefficient=.001,
        clip=.2,grad_clip=1.,kl_stop=.08,entropy_floor_fraction=.35,advantage="whole batch population z-score",
        gamma=1,confirmation_reserve_hours=1.5)
    lock=JOB/"production-freeze.json"
    if lock.exists():
        assert read(lock)==plan
    else:
        save(lock,plan)
    end=datetime.fromisoformat(read(JOB/"start.json")["deadline"])
    complete=0
    for gen,start in enumerate(plan["rounds"],1):
        if datetime.now(end.tzinfo)>end-timedelta(hours=plan["confirmation_reserve_hours"]):
            break
        for arm in ("P","G"):
            label=f"{arm}{gen}"
            cohort="train-1" if gen==1 else "train-"+label
            prev="init" if gen==1 else f"{arm}{gen-1}"
            block(cohort,"sample",start,1024,prev)
            train(cohort,arm,label)
            block("dev-"+label,"greedy",plan["dev_seed"],128,label)
        complete=gen
    assert complete>=1
    if not (JOB/"selected.json").exists():
        save(JOB/"selected.json",dict(generation=complete,checkpoints={a:read(JOB/"checkpoints"/
            f"{a}{complete}.json")["checkpoint"] for a in ("P","G")},rule=plan["selection"]))
    assert read(JOB/"selected.json")["generation"]==complete
    block("confirm-legacy","legacy",plan["confirm_seed"],1024)
    for arm in ("P","G"):
        block("confirm-"+arm,"greedy",plan["confirm_seed"],1024,f"{arm}{complete}")
    for arm in ("init","P","G"):
        block("sample-"+arm,"sample",plan["sampled_seed"],128,"init" if arm=="init" else f"{arm}{complete}")


if __name__=="__main__":
    with exclusive("campaign"):
        main()
