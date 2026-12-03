"""Keep native capacity while reducing the excess encoding capacity measured in the first two allocations."""
from contention import active
from bench import *
from profile_run import pinned
def main():
    if time.time()>DEADLINE-132:return
    pool=load_training(196608);panel=historical_panel();path=assets.verify(source())
    if time.time()>DEADLINE-95:return
    plan=read(OUT/"final-choice");c=read(OUT/"competition")
    c["encoder_limited"]=active(pool,panel,path,plan["input"],plan["backend"],"encoder_limited",4,3,1)
    emit("competition",c)
    assert pinned()==read(OUT/"frozen-before")
if __name__=="__main__":main()
