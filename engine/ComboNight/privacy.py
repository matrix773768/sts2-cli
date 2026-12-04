"""Independent testing of public features, native bindings and resource-complete natural collection."""
from study import *
from collections import Counter
def producer(key="P"):
    cfg=make(key,"combo","actor0-best",level="medium",tag="collect-v2",explore=True)
def check(key,n=64,diagnostic=False):
    pol=Policy(key);sample=roots("gate",n);spec={(j["seed"],len(j["prefix"])):j for j,f in sample}
    paths=sorted((LOG/"gate"/"M").glob("*.gz"))
    def one(p):
        jobs=[]
        for row in load(p)["rows"]:
            if not row["menus"] or (row["world"],row["entry_step"]) not in spec:continue
            m=row["menus"][(row["world"]+row["floor"])%len(row["menus"])];j=spec[row["world"],row["entry_step"]]
            base=dict(j,prefix=j["prefix"]+[a[1] for a in row["actions"][:m["step"]]],one_step=True,witness=True)
            for mode,salt in [("base",129),("order",129),("rng",129),("base",98831)]:
                jobs.append(dict(pol.job(base),private_challenge=mode,salt=salt))
        if not jobs:return Counter()
        raw=simulate(jobs,pol.exe,value=pol.value,organize=pol.actor);total=Counter()
        for i in range(0,len(raw),4):
            def visible(w):
                q=w["rows"][0];m=dict(w["search_log"][0]);m.pop("generation_ns");m.pop("inference_ns",None)
                return [q[k] for k in ("board","full_menu","logits","native")],m
            first=visible(raw[i])
            for w in raw[i+1:i+4]:assert first==visible(w),(jobs[i]["seed"],len(jobs[i]["prefix"]))
            total.update(roots=1,salt=1,rng=1,order=len(first[0][0]["bag"])>=2,options=first[1]["count"])
        return total
    total=Counter()
    with concurrent.futures.ThreadPoolExecutor(2 if os.getenv("REP12B_QUIET") else 5) as pool:
        for t in pool.map(one,paths):total.update(t)
    # Frozen outside policies and greedy actor produce identical complete runs after instrumentation.
    outer=native.scorer();ws=SPLITS["gate"][0];js=[full(w,infer=True,extended=True,night_labels=True) for w in range(ws,ws+8)]
    fresh=simulate(js,pol.exe,outer=outer);old={w["world"]:w for w in load(sorted((DATA/"greedy"/"gate").glob("*.gz"))[0])}
    for w in fresh:
        o=old[w["world"]];assert w["tape"]==o["tape"] and [(f["hp"],f["potions"]) for f in w["settled"]]==[(f["hp"],f["potions"]) for f in o["settled"]]
        if not diagnostic:assert all("after_deck" in f for f in w["settled"])
    prefix="learned-privacy-" if diagnostic else "privacy-"
    write(OUT/(prefix+key+".json"),dict(counts=dict(total),real_full_run_parity=8,config=pol.conf))
if __name__=="__main__":
    if sys.argv[1]=="make":producer()
    else:check(sys.argv[1])
