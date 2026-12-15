"""A capped, post-hoc population per world. No selection across worlds or model updates."""
from cradle import *
from rp_run import *
from rp_rescue import genome,Neighbor
from rp_marks import label
from random import Random




STARTS={
    "deep21":"revive/diverse/21.json.gz",
    "deep361":"revive/diverse/361.json.gz",
    "deep527":"revive/diverse/527.json.gz",
    "deep629":"revive/diverse/629.json.gz",
    "deep74":"pursuit/g89/00074.json.gz",
    "deep15":"pursuit/c242/00015.json.gz",
    "deep236":"pursuit/s804/00236.json.gz",
    "deep146":"seek/base/C/1811076351/0146.json.gz"
}


def episode(args):
    tag,src,end,budget=args
    h=JOB/"pursuit"/tag
    h.mkdir(exist_ok=False,parents=True)
    ref=pin(JOB/src)
    root=read(open_pin(ref))
    seed=root["seed"]
    plan=put(h/"plan.json",dict(anchor=ref,time=now().isoformat(),stop=end,cpu=budget,
        mode="descendants",code=sha(HERE/"rp_lineage.py"),selection="post hoc"))
    lab=ReplayLab(VERSION,h/"runtime")
    start=lab.cpu()
    pool=[]
    used=set()
    results=[]
    rng=Random(975013+seed)

    def accept(r,key):
        if r["status"] not in ("Death","Victory"):
            return
        m=label(r)
        w=r["world"]
        if len(m)!=2:
            return
        g=genome(w,30)
        nodes=[(x,identity(seed,w["tape"][:x["step"]])) for x in g if x["options"]]
        for x,k in nodes:
            used.add((k,x["selected"]))
        # Keep actual final progress and survival separately. Revisit high-resource
        # parents even if this particular draw of the last fight was poor.
        pool.append(dict(index=key,score=m[-1]["z"],health=m[-1]["hp"]/m[-1]["cap"],
            nodes=nodes,gene=g,tape=w["tape"]))

    def proposal():
        early=rng.random()<.53
        hp_weight=rng.choice([.1,.2,.35,1.2])
        rank=sorted(pool,key=lambda p:p["score"]+hp_weight*p["health"]+rng.gauss(0,.12),reverse=True)
        for p in rank:
            available=[]
            weights=[]
            for x,k in p["nodes"]:
                opts=[j for j in x["options"] if (k,j) not in used]
                if opts:
                    available.append((x,k,opts))
                    weights.append((2 if x["key"][1] in ("card","shop","route") else 1)*
                        (3 if early==(x["key"][0]<=39) else 1))
            if not available:
                continue
            x,k,opts=rng.choices(available,weights)[0]
            choice=rng.choice(opts)
            used.add((k,choice))
            gene=[]
            change=rng.choice([0.,.1,.24,.45])
            for y in p["gene"]:
                j=y["selected"]
                if y["step"]==x["step"]:
                    j=choice
                elif y["step"]>x["step"] and y["options"] and rng.random()<change:
                    j=rng.choice(y["options"])
                gene.append([y["key"],y["choices"][j]])
            return p,dict(start=x["step"],gene=gene,extra=None,edge=k,parent=p["index"],choice=choice)

    try:
        accept(root,-1)
        assert pool
        while time.time()<end and lab.cpu()-start<budget and len(results)<400:
            check()
            q=proposal()
            if q is None:
                break
            p,cfg=q
            before=lab.cpu()
            i=len(results)
            policy=Neighbor(dict(tape=p["tape"],rows=[]),cfg)
            policy.offset=tuple((y["key"][0],y["key"][1]) for y in p["gene"] if y["step"]<policy.cut)
            r=protected_play(lab,seed,"H",policy)
            data=put(h/f"{i:05}.json.gz",r)
            t=dict(trial=i,status=r["status"],ref=data,cut=policy.cut,plan=cfg,parent=p["index"])
            if r["verified"]:
                w=r["world"]
                assert w["tape"][policy.cut]==cfg["choice"] or r["status"]==REFUSED
                if r["status"] in ("Death","Victory"):
                    t.update(marks=label(r),trace=sig(w["tape"]),stats=outcome(r),floor=w["ov_end"]["floor"])
                accept(r,i)
            t.update(cpu=lab.cpu()-before,time=now().isoformat(),cumulative=lab.cpu()-start)
            if r["status"]=="Victory":
                put(h/f"win-{i}.json",t)
            results.append(put(h/f"{i:05}.receipt.json",t))
            if i%10==0 or t["status"]=="Victory":
                print(tag,i,len(pool),round(max(p["score"] for p in pool),3),round(t["cumulative"]),flush=True)
            if t["status"]=="Victory":
                break
        return put(h/"complete.json",dict(plan=plan,results=results,cpu=lab.cpu()-start))
    except Exception:
        put(h/"fault.json",dict(error=traceback.format_exc()))
        print(tag,traceback.format_exc(),flush=True)
        return put(h/"complete.json",dict(plan=plan,results=results,cpu=lab.cpu()-start,technical=True))
    finally:
        lab.close()


if __name__=="__main__":
    check()
    verify_backend()
    end=min(END.timestamp()-1050,time.time()+1200)
    tasks=[(k,v,end,870) for k,v in STARTS.items()]
    launch=put(JOB/"lineage.json",dict(time=now().isoformat(),tasks=tasks))
    with ProcessPoolExecutor(max_workers=len(tasks)) as executor:
        results=list(executor.map(episode,tasks))
    print(put(JOB/"lineage-final.json",dict(plan=launch,results=results)))
