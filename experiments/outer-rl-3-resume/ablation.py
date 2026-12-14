"""Mechanism probes on the same development roster. No confirmation seeds are used."""
from resume_job import *
from next_stage import dev,bank
from time import sleep


def run():
    active()
    while not (JOB/"panels/check-a01/result.json").exists():
        active()
        sleep(30)
    sleep(12)
    with exclusive("sequence"):
        candidates=bank()
        for name in ("resolve","fill"):
            dev(name,candidates[name])
        if left()>15300:
            dev("reorder",candidates["reorder"])


if __name__=="__main__":
    run()
