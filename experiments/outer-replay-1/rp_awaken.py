"""Cold, complete O96 rerun of historical development paths before adaptive continuation."""
from cradle import *
from rp_run import *
from rp_probe import fixed,world
from rp_marks import label


def run(tag,indices):
    check()
    verify_backend()
    h=JOB/"revive"/tag
    h.mkdir(exist_ok=False,parents=True)
    src=JOB/"lessons/archive/plan.json"
    plan=put(h/"plan.json",dict(src=pin(src),indices=indices))
    items=read(src)["items"]
    lab=ReplayLab(VERSION,h/"runtime")
    rows=[]
    try:
        for i in indices:
            x=items[i]
            r=fixed(lab,x["seed"],world(x))
            rec=put(h/f"{i}.json.gz",r)
            m=label(r)
            rows.append(dict(item=x,record=rec,marks=m,summary=outcome(r)))
            print(i,x["seed"],[(a["enemy"],a["z"]) for a in m],flush=True)
        print(put(h/"complete.json",dict(plan=plan,rows=rows)))
    finally:
        lab.close()


if __name__=="__main__":
    run(sys.argv[1],list(map(int,sys.argv[2:])))
