"""Read the same permanent build across Ranwid, the rest site and the live carry."""
from cradle import *
from rp_run import *
from rp_marks import label
from rp_assay import measure


def stage(v):
    q=v["proof"]
    board=q["entry"]["initial"]["board"]
    return dict(stats=v["label"],energy=board["energy"],hp=board["hp"],
        potions=board["potions"],uses=[x for x in q["fight"]["actions"] if "Potion" in x[2]])


def work(tag):
    check()
    verify_backend()
    home=JOB/"resources"/tag
    h=JOB/"growth/wave2"
    src=JOB/"seek/base_end/C/1814451841/0254.json.gz"
    r=read(src)
    w=r["world"]
    marks=label(r)
    points=[next(x for x in w["rows"] if x["step"]==i) for i in (637,639,643,689)]
    assert all(x["ov_pre"]["deck"]==points[0]["ov_pre"]["deck"] for x in points)
    plan=put(home/"plan.json",dict(source=pin(src),points=[x["step"] for x in points],parent=pin(h/"summary.json")))
    lab=ReplayLab(VERSION,home/"runtime")
    result=[]
    try:
        for row in points:
            t=row["step"]
            s=row["ov_pre"]
            assert s["phase"]=="MapChoice"
            cases=[]
            if t in (637,643):
                previous=read(h/f'3-{2 if t==637 else 3}.json')
                assert previous["step"]==t
                for a in previous["marks"]:
                    v=read(open_pin(a["ref"]))
                    cases.append(dict(ref=a["ref"],**stage(v)))
            else:
                for m in marks:
                    if t==689 and m["boss"]==3:
                        continue
                    for i in range(5):
                        v=measure(lab,r["seed"],w,row,m["enemy"],i,"rp1-growth",
                            hp="actual" if t==689 else "full",stage=m["boss"])
                        f=put(home/f'{t}-{m["boss"]}-{i}.json.gz',v)
                        cases.append(dict(ref=f,**stage(v)))
            group=dict(step=t,source={k:s[k] for k in ("floor","hp","max","native_counters","gold","potions")},
                       data=cases)
            result.append(group)
            print(t,[(c["energy"],c["stats"]["potions"],round(c["stats"]["mark"]["z"],3)) for c in cases],flush=True)
        print(put(home/"summary.json",dict(plan=plan,groups=result)))
    finally:
        lab.close()


if __name__=="__main__":
    work(sys.argv[1])
