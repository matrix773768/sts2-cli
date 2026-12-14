"""Ablate the promising intermediate prior on the same development roster."""
from resume_job import *
from next_stage import dev,pace,reserve
from variants import rules,m3,panel,camp
from time import sleep


def stages(alpha,acts):
    return rules(**{k:m3(alpha,acts=acts) for k in ("route","card","rest","smith")})


def anatomy():
    return dict(road10=rules(route=m3(.1)),late10=stages(.1,[2]),early10=stages(.1,[1]),
                card10=rules(card=m3(.1)),late03=stages(.03,[2]),
                latefree=rules(route=m3(acts=[2]),card=m3(.1,acts=[2])),
                route03=rules(route=m3(.03)),split=rules(route=m3(.03,acts=[2]),card=m3(.10),rest=camp(.72,.82)))


def run():
    while not (JOB/"panels/check-reorder/result.json").exists():
        active()
        sleep(30)
    sleep(15)
    with exclusive("sequence"):
        for tag in ("road10","late10","early10"):
            speed=sum(read(JOB/f"panels/check-{l}/result.json")["wall_s"] for l in ("resolve","fill","reorder"))/3072
            if left()<reserve()+max(.62,speed)*11500+1200:
                print("resource reserve",round(left()),speed)
                return
            dev(tag,anatomy()[tag])


if __name__=="__main__":
    run()
