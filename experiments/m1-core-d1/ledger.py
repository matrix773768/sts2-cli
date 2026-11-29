"""Account measured single-worker stages, cold build slots and unmetered overhead."""
import platform
import sys
import numpy as np
import torch
from data import E,read,save

def main():
    stages={p.stem:read(p)["seconds"] for p in sorted(E.glob("*-cost.json"))}
    stages.update({p.stem:read(p)["seconds"] for p in sorted(E.glob("*-fit.json"))})
    for key in ("pilot","audit","diagnostics","v2-c","kernel-check","training-curves"):
        stages[key]=read(E/(key+".json"))["seconds"]
    cold_cargo_wall=149
    # Includes generator and evidence serialization not enclosed by stage timers,
    # repeated inspections, QA, preparation, startup and engineering probes.
    allowance=300
    save("ledger.json",dict(single_worker_stages_s=stages,cargo_wall_s=cold_cargo_wall,cargo_workers=2,
         unmetered_allowance_s=allowance,charged_worker_min=(sum(stages.values())+2*cold_cargo_wall+allowance)/60,
         hard_cap_worker_min=60,python=sys.version,numpy=np.__version__,torch=torch.__version__,platform=platform.platform(),
         training_threads=1,simulation_workers=1,training_device="cpu"))
if __name__=="__main__":main()
