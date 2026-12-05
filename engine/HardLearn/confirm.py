"""Execute a pre-admitted study on two new, separately frozen development-independent panels."""
from assess import executed,summary
from engine_eval import new_entries
from learn_paths import HARD,OUT,read,seal,sha


def main():
    admission=OUT/"confirmation-admission.json"
    accepted=read(admission)["qualified"]
    if not accepted:
        print("No qualifying treatment. Independent panels stay closed.",flush=True)
        return
    plans={s:new_entries(s) for s in ("confirm-hard","confirm-natural")}
    configs=[dict(name=a,budget=a,weight=None) for a in ("A32","O64","O96")]
    configs+=[dict(name=a,budget="A32",weight=read(HARD/f"battle-{a}.json")["definition"]["weight"])
              for a in ("V16384","V65536")]
    configs+=accepted
    seal(OUT/"confirmation-seal.json",dict(admission=sha(admission),arms=configs,
         panels={k:dict(sha256=stamp,fights=len(rows)) for k,(rows,stamp) in plans.items()},
         success="own budget baseline, Hard 95% world-cluster interval lower > 0, rescue >= new deaths; Natural ordinary mean >= -0.25",
         budget="frozen A32/O64/O96 compact original menu CPU; independent frozen native tape; no old sealed worlds"))
    for stage,(rows,panel) in plans.items():
        results={}
        axis=("Elite","Boss","Hard") if stage=="confirm-hard" else ("Ordinary","Natural")
        from assess import compile_rows
        for cfg in configs:
            name,budget,weight=(cfg[k] for k in ("name","budget","weight"))
            r=executed(stage,name,rows,panel,budget,weight,name not in ("A32","O64","O96","V16384","V65536"))
            results[name]=r
            if budget in results and name!=budget:
                base=compile_rows(results[budget]["files"])[0]
            else:
                base=compile_rows(results["A32"]["files"])[0]
            summary(stage,name,r,base,axis)


if __name__=="__main__":
    main()
