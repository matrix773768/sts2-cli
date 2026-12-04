from identity import *
# Already launched dependency waiters report their upstream state. Once dependencies settle the
# worker itself must publish checkpoints; this helper never marks computation as progressing.
while not (LOG/"stop").exists() and time.time()<GATE:
    active=0
    for tag,dep in [("v1-aux","v1-main"),("v1-main","g1-dev"),("v1-small","g1-dev")]:
        if not (LOG/"queue"/(tag+".done")).exists() and not (LOG/"queue"/(dep+".done")).exists():
            with (LOG/(tag+".log")).open("a") as f:f.write(f"awaiting {dep} at {time.time()}\n")
            active+=1
    if not active:break
    time.sleep(50)
