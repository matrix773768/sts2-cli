"""Compare forecasts at reached physical boundaries with that battle's actual eventual HP."""
from evaluate import *
def analyze(stage,arm,alpha):
    observed=[]
    for block in blocks(stage,arm):
        for r in block["rows"]:
            w=r["world"];hp=r["hp"]
            for m in r["menus"]:
                if not m["deploy"]:continue
                idx=m["chosen"]
                if m["terminal"][idx]:continue
                picked=m["actions"][idx];at=m["step"]+len(picked)-1
                assert at in r["C"] and picked==r["actions"][m["step"]:at+1]
                raw=m["raw"][idx];probe=m["probe"][idx]
                observed.append([w,hp,raw,probe,(1-alpha)*raw+alpha*probe])
    result={}
    for pos,key in enumerate(("raw","probe","corrected"),2):
        delta=[row[pos]-row[1] for row in observed]
        if not delta:continue
        result[key]=dict(n=len(delta),bias=mean(delta),mae=mean(map(abs,delta)),rmse=math.sqrt(mean(x*x for x in delta)),
            nonpositive=sum(row[pos]<=0 for row in observed),actual_dead=sum(row[1]==0 for row in observed),
            false_nonpositive=sum(row[pos]<=0<row[1] for row in observed),missed_death=sum(row[pos]>0==row[1] for row in observed))
    return result
if __name__=="__main__":
    import math
    while not (OUT/"formal-battle-metrics.json").exists():time.sleep(2)
    conf=read(OUT/"formal-seal.json")
    write(OUT/"realized-boundary-errors.json",{stage:analyze(stage,arm,conf["alpha"]) for stage,arm in [("dev",str(conf["alpha"])),("formal-battle","B")]})

