"""Follow the fixed readout replication by the factorial and scope controls, then matched forks."""
from resume_job import *
from time import sleep
from factorial import register,execute
import mechanism_repeat
import next_stage


def after(name):
    while not (JOB/f"panels/{name}/result.json").exists():
        active()
        sleep(40)
    sleep(15)


def run():
    after("repeat-free")
    with exclusive("sequence"):
        execute(register())
    mechanism_repeat.run()
    with exclusive("sequence"):
        next_stage.train()


if __name__=="__main__":
    run()
