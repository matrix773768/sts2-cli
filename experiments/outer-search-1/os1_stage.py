"""Policy-space search on the same natural development seeds."""
from os1_screen import *


def staged(version="complete",variant="blend",start=0,margins=(.006,.006,.006),skips=(0.,.009,.016),
           safety=(.20,.035,0.),minimum=(-1.,-1.,-1.),up=.004):
    p=table(version,variant,0.,0.,up)
    fit=read(open_pin(p["fit"]))
    vals={}
    for name,x in fit["coefficient"].items():
        v=fit["coefficient"]["-"][0]
        vals[name]=round(.55*x[0][0][2]+.45*(x[0][1][2]-v[1][2]),7)
    stages=[dict(margin=m,skip=q,survival=s,min_score=t)
            for m,q,s,t in zip(margins,skips,safety,minimum,strict=True)]
    p.update(method="stage",start=start,mid=8,survival=vals,stages=stages)
    return p


def freeze(labels,tag,n=768,first=DEV):
    scheduled=[]
    for suffix,p in labels:
        name="dev-"+tag+"-"+suffix
        plan(name,first,n,p)
        scheduled.append(name)
    fixed(JOB/"stages"/(tag+".json"),dict(plans=[pin(home(name)/"plan.json") for name in scheduled],
        reference=pin(home("dev-raw")/"plan.json")))
    return scheduled


def designs(tag):
    if tag=="long":
        return [("value",table("complete","blend",0.,.006,.004)),
                ("pivot",staged(start=8)),
                ("curve",staged()),
                ("thin",staged(start=6,skips=(.007,.016,.026),margins=(.01,.002,.003))),
                ("focus",staged(minimum=(.028,.019,.019),skips=(0.,0.,0.))),
                ("pick",staged(variant="pick",skips=(.004,.014,.023)))]
    from os1_new import proposals
    return proposals(tag)


def execute(tag,previous=None,n=768):
    labels=freeze(designs(tag),tag,n)
    print("prepared",labels,now().isoformat(),flush=True)
    if previous:
        while not (home(previous)/"result.json").exists():
            active()
            assert not list(home(previous).glob("*.failure.json"))
            time.sleep(20)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(1) as review:
        futures=[]
        for label in labels:
            run(label)
            # Avoid mutating the supervisor's shared Python globals in a second thread.
            futures.append(review.submit(subprocess.run,[sys.executable,"-u",str(HERE/"os1_follow.py"),"dev-raw",label],check=True))
        for f in futures:
            f.result()


if __name__=="__main__":
    execute(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else None,int(sys.argv[3]) if len(sys.argv)>3 else 768)
