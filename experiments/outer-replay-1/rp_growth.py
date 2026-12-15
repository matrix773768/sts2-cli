"""Cross-world case finding. Keep before/after diagnostics off the search comparison."""
from cradle import *
from rp_run import *
from rp_marks import label
from rp_assay import measure
from rp_probe import world
from rp_native_reject import signature


CASES=[
    ("guide","G",1810660227,89),("base","C",1811076351,146),
    ("base","C",1813772708,180),("guide","G",1813547907,204),
    ("guide","G",1812570638,136),
    ("old","D",1728788726,445),("old","D",1729382901,566),
    ("old","D",1726665628,804)
]


def source(case):
    panel,arm,seed,idx=case
    if panel=="old":
        items=read(JOB/"lessons/archive/plan.json")["items"]
        item=items[idx]
        assert item["seed"]==seed
        return item["ref"]
    if panel=="pursuit":
        return pin(JOB/panel/arm/f"{idx:05}.json.gz")
    h=JOB/"seek"/panel/arm/str(seed)
    return read(h/f"{idx:04d}.receipt.json")["file"]


def trajectory(case,ref):
    if case[0]=="old":
        w=world(dict(ref=ref))
    else:
        r=read(open_pin(ref))
        assert r["verified"]
        label(r)
        w=r["world"]
    assert w["status"] in ("Death","Victory")
    return w


def anchors(w):
    f=[a for a in w["settled"] if a["boss"]>=3]
    assert f and f[0]["boss"]==3
    routes=[row for row in w["rows"] if row["ov_pre"]["act"]==3 and row["ov"]["kind"]=="route"
            and row["step"]<f[0]["entry_step"]]
    assert len(routes)>=5
    return f,[routes[0],routes[len(routes)//2],routes[-3],routes[-1]]


def run(tag,dose,cases):
    check()
    verify_backend()
    h=JOB/"growth"/tag
    h.mkdir(exist_ok=False,parents=True)
    items=[dict(case=c,ref=source(c)) for c in cases]
    plan=put(h/"plan.json",dict(cases=items,draws=dose,code=sha(HERE/"rp_growth.py"),selection="post hoc"))
    lab=ReplayLab(VERSION,h/"runtime")
    groups=[]
    start=lab.cpu()
    try:
        for j,item in enumerate(items):
            case=item["case"]
            seed=case[2]
            w=trajectory(case,item["ref"])
            f,points=anchors(w)
            for k,row in enumerate(points):
                s=row["ov_pre"]
                marks=[]
                rejected=[]
                for enemy in f:
                    stage=enemy["boss"]
                    for i in range(dose):
                        check()
                        try:
                            trial=measure(lab,seed,w,row,enemy["enc"],i,"rp1-growth",stage=stage)
                        except RuntimeError:
                            if lab.bridge.proc is None or lab.bridge.proc.poll() is None:
                                raise
                            msg=(lab.bridge.work/"stderr").read_text(errors="replace")
                            if not signature(msg):
                                raise
                            rejected.append([stage,i,signature(msg)])
                            lab.replace_collector()
                            continue
                        ref=put(h/f"{j}-{k}-{stage}-{i}.json.gz",trial)
                        marks.append(dict(ref=ref,label=trial["label"]))
                point=dict(case=j,point=k,step=row["step"],seed=seed,floor=s["floor"],hp=s["hp"],max=s["max"],
                    cards=[[c["kind"],c["level"]] for c in s["deck"]],relics=s["relics"],potions=s["potions"],
                    counters=s["native_counters"],marks=marks,rejected=rejected)
                groups.append(point)
                put(h/f"{j}-{k}.json",point)
                print(seed,k,s["floor"],[round(fmean(a["label"]["mark"]["z"] for a in marks if
                    a["label"]["stage"]==stage),3) for stage in sorted({a["label"]["stage"] for a in marks})],flush=True)
        print(put(h/"summary.json",dict(plan=plan,groups=groups,cpu=lab.cpu()-start)))
    finally:
        lab.close()


if __name__=="__main__":
    run(sys.argv[1],int(sys.argv[2]),CASES if len(sys.argv)==3 else read(JOB/"selections"/sys.argv[3]))
