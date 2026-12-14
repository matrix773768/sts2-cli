"""Audit the entry-change stratum separately. No choice or outcome used."""
from os0_check import execute,delta
from os0_run import *


def main():
    roles=read(ROOT/"freeze.json")["roles"]
    excluded={s for role in ("dev","confirm") for s,t in read(ROOT/(role+".json.gz"))["exclusions"]}
    results=[]
    with tools() as (s,actor):
        for seed in roles["dev"]+roles["confirm"]:
            r=read(ROOT/"roots"/f"{seed}.json.gz")
            if "Pantograph" not in dict(r["pre"]["relics"]):
                assert seed not in excluded
                continue
            for i in (0,1):
                a,q=query(r,i,2,0)
                x=execute(s,a,q)["outer_root"]
                old={k:v for k,v in q.items() if not k.startswith("os0_")}
                y=execute(s,seed,old)["outer_root"]
                equal(x["pre_move"],y["source"])
                results.append(dict(seed=seed,excluded=seed in excluded,option=i,max=x["pre_move"]["max"],
                    camp=x["pre_move"]["hp"],move=x["entered"]["hp"],actual=x["initial"]["board"]["hp"],
                    standard=y["initial"]["board"]["hp"],changes=delta(x["pre_move"],x["entered"]),
                    board_changes=delta(x["initial"]["board"],y["initial"]["board"])))
    assert excluded=={x["seed"] for x in results if x["move"]!=x["camp"]}
    fixed(ROOT/"triggers.json",results)
    print("Pantograph",len(results), Counter((x["move"]-x["camp"],x["actual"]-x["standard"]) for x in results),flush=True)


if __name__=="__main__":
    main()
