"""Small common-key diagnostic. Snapshot progression and siblings are post-hoc."""
from cradle import *
from rp_run import *
from rp_marks import label
from rp_assay import measure
from rp_query import enemies
from rp_pursue import HOT
from rp_native_reject import signature


def siblings():
    entries=[("anchor",HOT)]+[(str(i),JOB/"pursuit/last1"/f"{i:05}.json.gz")
        for i in (237,25,18,197,87,0,40,118,156)]
    for name,path in entries:
        r=read(path)
        if len(label(r))!=2:
            # If no second boss has been reached, use the known final slot from
            # the FULL sibling only as a query hypothesis. Native must verify it.
            assert label(r)[0]["enemy"]==label(read(HOT))[0]["enemy"]
        yield name,path,8


def run(tag,scope):
    check()
    verify_backend()
    h=JOB/"pairs"/tag
    h.mkdir(exist_ok=False,parents=True)
    if scope=="hot":
        items=list(siblings())
    else:
        items=[(c["id"],open_pin(c["ref"]),c["n"]) for c in read(JOB/"selections"/(scope+".json"))]
    plan=put(h/"plan.json",dict(items=[[k,pin(f),n] for k,f,n in items],scope=scope,code=sha(HERE/"rp_pairs.py")))
    lab=ReplayLab(VERSION,h/"runtime")
    results=[]
    fails=[]
    start=lab.cpu()
    try:
        for name,f,n in items:
            r=read(f)
            seed=r["seed"]
            w=r["world"]
            marks=label(r)
            assert marks and r["verified"]
            pair=[q["enemy"] for q in marks]
            if len(pair)==1:
                v,=lab.audit_extra.check([dict(seed=seed,act2_replay=w["tape"][:marks[0]["step"]-1])])
                assert v["glory"]==pair[0] and scope=="hot"
                pair.append(label(read(HOT))[1]["enemy"])
            routes=[row for row in w["rows"] if row["ov_pre"]["act"]==3 and
                row["ov"]["kind"]=="route" and row["step"]<marks[0]["step"]]
            near=routes[-1]
            cases=[("ready",near,"full",n,[3,4])]
            if len(marks)==2:
                between=next(row for row in w["rows"] if row["step"]==marks[1]["step"]-1)
                assert between["ov_pre"]["phase"]=="MapChoice"
                cases.append(("carry",between,"actual",n,[4]))
            if name=="237" and scope=="hot":
                cases.extend([("arrival",routes[0],"full",n,[3,4]),("middle",routes[len(routes)//2],"full",n,[3,4]),
                              ("shop",routes[-3],"full",n,[3,4])])
            for context,row,hp,count,stages in cases:
                for stage in stages:
                    enemy=pair[stage-3]
                    for k in range(count):
                        check()
                        t=f"{name}-{context}-{stage}-{k}"
                        try:
                            item=measure(lab,seed,w,row,enemy,k,"rp1-"+scope,hp=hp,stage=stage)
                        except RuntimeError:
                            if lab.bridge.proc is None or lab.bridge.proc.poll() is None:
                                raise
                            text=(lab.bridge.work/"stderr").read_text(errors="replace")
                            if not signature(text):
                                raise
                            fails.append(dict(key=t,reason=signature(text)))
                            lab.replace_collector()
                            continue
                        ref=put(h/(t+".json.gz"),item)
                        a=item["label"]
                        results.append(dict(id=name,case=context,seed=seed,measured=a,ref=ref,
                             floor=row["ov_pre"]["floor"],build=group(row["ov_pre"])))
                        print(t,enemy,round(a["mark"]["z"],3),a["exit"],flush=True)
        print(put(h/"summary.json",dict(plan=plan,rows=results,rejections=fails,cpu=lab.cpu()-start)))
    finally:
        lab.close()


if __name__=="__main__":
    run(*sys.argv[1:])
