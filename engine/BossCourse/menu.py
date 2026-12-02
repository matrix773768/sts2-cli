"""Enumerate single physical alternatives at an observed divergent decision, then use a frozen Actor."""
from common import *
from replay import episode,script
from produce import produce

def main():
    roots=read(WORK/"witness-roots.json.gz");tasks=[];plan=[]
    for case in read(WORK/"retest-design.json.gz"):
        arm=case["arms"]["base"];ep=episode(arm["ep"]);i=arm["start"];s=ep["steps"][i]
        for native in range(len(s["full_menu"])):
            root=roots[case["root"]];j=fight(root,100)
            j.update(script=script(ep,i)+[[s["key"],native]],prune=False)
            tasks.append(("latest","menu-sweep",root,j,None))
        plan.append(dict(root=case["root"],key=s["key"],step=i,size=len(s["full_menu"]),baseline=s["native"]))
    write(WORK/"menu-design.json.gz",plan)
    rows=produce(tasks,"menu")
    assert all(r["script_hits"]==len(r["policy"]["script"]) for r in rows)
if __name__=="__main__":main()
