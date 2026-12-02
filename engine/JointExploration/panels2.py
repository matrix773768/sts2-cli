"""Independent new natural roots; only public anchors leave the screening stage."""
from collections import Counter
from joint import *

def confirmation():
    locked=exclusions()
    for n in ("historical","natural","plain-roots"):
        locked.update(s["world"] for s in gz(OLD/(n+".json.gz")))
    ds=Dataset();locked.update(w for w, in ds.db.execute("select distinct world from root"));ds.close()
    goals={"B":TARGET//4,"C":TARGET*3//4};n=Counter();seen=Counter();screen=Counter()
    world=START;roots=[];seeds=[]
    with workers(scratch=OUT) as donor,workers(exe=FROZEN,scratch=OUT) as ref:
        while any(n[k]<goals[k] for k in goals):
            ss=[]
            while len(ss)<32:
                if split(world)=="validation":
                    assert world not in locked;ss.append(world)
                world+=1
            seeds.extend(ss)
            jobs=[dict(fulljob(w),record_roots=True) for w in ss]
            chosen=[]
            for w,j,r in zip(ss,jobs,run(donor,jobs),strict=True):
                assert not r["interventions"]
                kind="B" if int(stable("kind",w)[:8],16)%4==0 else "C"
                if n[kind]>=goals[kind]:continue
                es=[e for e in r.get("entries",[]) if e["room"] in ("Weak","Normal","Elite","Boss")]
                if not es:continue
                key=lambda e:(e["act"],e["room"],e["boss"])
                e=min(es,key=lambda e:(seen[key(e)],stable("entry",w,e["floor"],e["enc"])))
                seen[key(e)]+=1
                rr=dict(e,seed=w,prefix=r["tape"][:e["pos"]],assist=False,id=stable("9d2a",w,e["floor"]))
                chosen.append((kind,rr,fight(rr,0,witness=True,effect_events=True)))
            if not chosen:continue
            for (kind,rr,j),r in zip(chosen,run(ref,[j for _,_,j in chosen]),strict=True):
                if n[kind]>=goals[kind]:continue
                assert r["valid"];u=unpack(record(rr,"latest","reference",j,r,"frozen-9d0"))
                s=choose(u,"validation","confirm",kind);screen[kind]+=1
                if not s:continue
                ep=u["episode"]
                s["public"]=s["job"]["restore_c"]["state"]["board"] if kind=="C" else expanded(ep["steps"][0]["board"],ep["cards"])
                n[kind]+=1;roots.append(s)
            if len(seeds)%256==0:print(len(seeds),n,flush=True)
    roots.sort(key=lambda s:stable("confirm-order",s["world"]))
    zipout(OUT/"confirm.json.gz",roots)
    save(OUT/"screen.json",dict(donors=seeds,attempted=screen,accepted=n))
if __name__=="__main__":confirmation()
