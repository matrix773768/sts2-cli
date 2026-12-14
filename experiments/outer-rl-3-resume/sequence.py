"""Run the locked training comparison, keeping one Windows job active at a time."""
from resume_job import *
from time import sleep
from next_stage import dev,forks
import weak_train,placebo


def run():
    while not (JOB/"panels/check-early10/result.json").exists():
        active()
        sleep(30)
    sleep(15)
    plan=weak_train.setup()
    with exclusive("sequence"):
        placebo.test()
        dev("first",placebo.policy(),forced=True)
        weak_train.train(plan)
        weak_train.train(plan,True)
        weak_train.evaluate(plan)


if __name__=="__main__":
    run()
