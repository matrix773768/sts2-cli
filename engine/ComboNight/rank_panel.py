"""Continuation-matched counterfactual evaluation on held-out menus, isolated from training labels."""
from study import *
from collections import defaultdict
import hashlib
def collect(gen,nmenus=384):
    conf=read(OUT/(gen+"-producer.json"));pol=Policy(conf["policy"])
    pol.exe=binary("cached-v1" if "cached-v1" in conf["collector"]["path"] else "branch-v1")
    buckets=defaultdict(list);shards=sorted((DATA/gen/"dev").glob("*.gz"))
    for path in shards:
        worlds=load(path);logs=load(LOG/(gen+"-menus")/"dev"/path.name)
        for w,data in zip(worlds,logs):
            assert w["world"]==data["world"]
            which={a[0]:f for f in w["settled"] for a in f["actions"]}
            for m in data["menus"]:
                f=which.get(m["step"]);opts=m["options"]
                if f is None or len(opts)<2:continue
                distinct={}
                for o in opts:distinct.setdefault(o["state"],o)
                if len(distinct)<2:continue
                enc=f["room"] if f["room"] in ("Elite","Boss") else "ordinary"
                key=hashlib.blake2b(str((w["world"],m["step"])).encode(),digest_size=8).hexdigest()
                buckets[enc].append((key,path.name,w["world"],m["step"]))
    chosen=defaultdict(set)
    for k,pool in buckets.items():
        for _,sh,w,s in sorted(pool)[:nmenus//3]:chosen[sh].add((w,s))
    dest=LOG/(gen+"-rank-dev")
    def one(name):
        out=dest/name
        if out.exists():return
        worlds=load(DATA/gen/"dev"/name);logs=load(LOG/(gen+"-menus")/"dev"/name);result=[]
        for w,data in zip(worlds,logs):
            which={a[0]:f for f in w["settled"] for a in f["actions"]}
            for m in data["menus"]:
                if (w["world"],m["step"]) not in chosen[name]:continue
                f=which[m["step"]];entry=f["entry_step"];prefix=w["tape"][entry:m["step"]]
                opts=list({o["state"]:o for o in reversed(m["options"])}.values());opts.sort(key=lambda o:o["rank"])
                if len(opts)>5:opts=[opts[j] for j in np.linspace(0,len(opts)-1,5,dtype=int)]
                jobs=[];rows=[]
                for o in opts:
                    force=prefix+o["actions"];end=data["states"][o["state"]]
                    j=full(w["world"],task="C",act=1,floor=f["floor"],enc=f["enc"],room=f["room"],boss=f["boss"],pct=0,prefix=w["tape"][:entry],force=force,night_forced_steps=len(force))
                    jobs.append(j);rows.append(dict(force=force,end=end))
                raw=pol.sim(jobs)
                for row,world in zip(rows,raw):
                    actual,=world["settled"];seq=row["force"];end=row["end"]
                    assert [a[1] for a in actual["actions"][:len(seq)]]==seq
                    if end.get("terminal"):assert len(actual["actions"])==len(seq) and actual["hp"]==end["hp"]
                    else:assert next(b for s,b in actual["cs"] if s==len(seq)-1)==end
                    row["terminal_hp"]=actual["hp"]
                result.append(dict(world=w["world"],entry=entry,step=m["step"],room=f["room"],deck=[w["cards"][x] for x in f["deck"]],options=rows))
        dump(out,result)
    with concurrent.futures.ThreadPoolExecutor(2 if os.getenv("REP12B_QUIET") else 6) as pool:list(pool.map(one,sorted(chosen)))
    sums=[r for p in sorted(dest.glob("*.gz")) for r in load(p)]
    dump(OUT/(gen+"-rank-certificate.json"),dict(menus=len(sums),worlds=len(set(r["world"] for r in sums)),alternatives=sum(len(m["options"]) for m in sums),
        frozen_continuation=pol.conf,forced_prefix_assertions=True,selection="pre-outcome hash, balanced encounter room, max 5 distinct projections",binary=assets.entry(pol.exe)))
if __name__=="__main__":collect(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 384)
