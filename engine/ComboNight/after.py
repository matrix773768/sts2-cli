from identity import *
import subprocess
tasks=sys.argv[1].split(",")
for tag in tasks:
    p=LOG/("queue-quiet" if tag.startswith("q-") else "queue")/(tag+".done")
    heartbeat=0
    while not p.exists():
        if time.time()-heartbeat>=90:print("awaiting",tag,flush=True);heartbeat=time.time()
        time.sleep(2)
    r=read(p)
    if r["exit"]!=0:raise RuntimeError((tag,r["reason"],r["exit"]))
sys.exit(subprocess.call(sys.argv[2:]))
