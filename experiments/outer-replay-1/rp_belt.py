"""Counterfactual diagnosis only. Remove a voluntary discard, never manufacture a potion."""
from cradle import *
from rp_run import *
from rp_assay import measure
from rp_marks import label


def replay(process,seed,path):
    v,=process.check([dict(seed=seed,act2_replay=path)])
    assert "failure" not in v and v["steps"]==len(path)
    return v


def preserve(lab,viewer,d,seed):
    w=d["world"]
    marks=label(d)
    assert len(marks)==2 and d["status"]=="Death"
    i=marks[1]["step"]-1
    row=next(r for r in w["rows"] if r["step"]==i)
    assert row["ov_pre"]["phase"]=="MapChoice"
    f=w["settled"][-2]
    actions=f["actions"]
    drops=[t for t in actions if t[2].startswith("DiscardPotion")]
    assert len(drops)==1
    cut=drops[0][0]
    prefix=w["tape"][:cut]
    before=replay(viewer,seed,w["tape"][:i])
    assert before["end"]==row["ov_pre"]
    todo=[action for t,_,action in actions if t>cut]
    if len(prefix)+1+len(todo)!=i:
        return dict(reason="other settlement")
    for act in todo:
        state=replay(lab.audit_extra,seed,prefix)
        match=[n for n,a in state["rr_legal"] if a==act]
        if len(match)!=1:
            return dict(reason="binding",step=len(prefix),wanted=act)
        prefix=prefix+match
    after=replay(viewer,seed,prefix)
    if after["death"] or after["end"]["phase"]!="MapChoice":
        return dict(reason="outcome")
    keys=[k for k in before["end"] if k not in ("potion_slots","potions")]
    changes=[k for k in keys if before["end"][k]!=after["end"][k]]
    if changes:
        return dict(reason="other drift",changed=changes)
    def frames(data,skip):
        return [[x[k] for k in ("action","card","round","hero","block","enemies","after","hand")]
            for x in data["actions"] if x["step"]!=skip]
    if frames(before,cut)!=frames(after,None):
        return dict(reason="changed play")
    if len(after["end"]["potions"])!=1 or before["end"]["potions"]:
        return dict(reason="belt difference")
    return dict(reason="paired",before=before["end"],after=after["end"],old=w["tape"][:i],new=prefix,
         missing=drops[0],enemy=marks[-1]["enemy"],frames=sig(frames(after,None)))


def run(tag,n):
    check()
    h=JOB/"belt"/tag
    h.mkdir(exist_ok=False,parents=True)
    paths=sorted((JOB/"book").glob("*/*.json.gz"))
    assert len(paths)==48
    items=[dict(seed=d["seed"],arm=d["arm"],index=d["index"],ref=d["file"])
        for p in paths for d in read(p)["rows"] if d["inside"] and
        len(d.get("marks",[]))==2 and d["marks"][0]["discard"]==1]
    assert len(items)==12
    plan=put(h/"plan.json",dict(items=items,n=n,code=sha(HERE/"rp_belt.py")))
    lab=ReplayLab(VERSION,h/"runtime")
    viewer=BoundaryReplay(open_pin(read(JOB/"observer/f1/binary.json")["observer"]),True)
    rows=[]
    try:
        for j,item in enumerate(items):
            seed=item["seed"]
            result=preserve(lab,viewer,read(open_pin(item["ref"])),seed)
            ref=put(h/f"{j}.json.gz",result)
            data=dict(**item,proof=ref,reason=result["reason"])
            if result["reason"]=="paired":
                data.update(enemy=result["enemy"],potion=result["after"]["potions"][0],hp=result["after"]["hp"],runs=[])
                for i in range(n):
                    for side,key in [("before","old"),("after","new")]:
                        path=result[key]
                        point=dict(ov_pre=result[side],step=len(path))
                        value=measure(lab,seed,dict(tape=path),point,result["enemy"],i,"rp1-belt",hp="actual",stage=4)
                        f=put(h/f"{j}-{i}-{side}.json.gz",value)
                        data["runs"].append(dict(side=side,ref=f,stats=value["label"],actions=[
                            a for a in value["proof"]["fight"]["actions"] if "Potion" in a[2]]))
            print(j,seed,data["reason"],data.get("potion"),[round(x["stats"]["mark"]["z"],3) for x in data.get("runs",[])],flush=True)
            put(h/f"{j}.receipt.json",data)
            rows.append(data)
        print(put(h/"summary.json",dict(plan=plan,results=rows)))
    finally:
        viewer.close()
        lab.close()


if __name__=="__main__":
    run(sys.argv[1],int(sys.argv[2]))
