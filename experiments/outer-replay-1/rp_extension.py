"""Seal learning trial before any arm opens these ancestors."""
from cradle import *
from rp_run import put

if __name__=="__main__":
    roster=read(JOB/"roster.json")
    batch=roster["pool"][4:]
    for row in batch:
        assert not list((JOB/"seek").glob("*/*/"+str(row["seed"])))
    print(put(JOB/"additional.json",dict(roster=pin(JOB/"roster.json"),time=now().isoformat(),
        pool=batch,arm="L",reference=["C","G"],cap=480,family=roster["family"],
        fit="deduplicated RP0 + post hoc old seed siblings, no new ancestors",
        target="actual boss continuous progress, resource-aware, direct card and smith sampling on observed enemy")))
