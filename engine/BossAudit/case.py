"""Inspect the first disagreement in an H3 fight solved by Best 5120."""
from evaluate import load, save, job, run, pool
ROOT_ID="94107536/702f594189ab0c80bbdb8ea4e045a59e1ce930f251ced8e229919841d098653a"

def main():
    root=next(r for r in load("roots.json.gz") if r["id"]==ROOT_ID)
    j=dict(job(root,100),detail=True)
    rows={}
    for model in ("latest","combat"):
        with pool(model,label="-case") as w:rows[model]=run(w,[j])[0]
    a,b=(rows[k]["detail"] for k in ("latest","combat"))
    pos=next(i for i,(x,y) in enumerate(zip(a,b)) if x["native"]!=y["native"])
    assert a[pos]["board"]==b[pos]["board"] and a[pos]["menu"]==b[pos]["menu"]
    j["force"]=[x["native"] for x in b[:pos+1]]
    with pool("latest",label="-case") as w:rows["latest_switched"]=run(w,[j])[0]
    save("case.json.gz",dict(id=ROOT_ID,first_divergence=pos,rows=rows))
    for key,row in rows.items():
        step=row["detail"][pos]
        print(key,pos,step["menu"][step["native"]],step["board"]["turn"],[(c["kind"],c["level"]) for c in step["board"]["hand"]],row["settled"],row["mapped"])
if __name__=="__main__":main()
