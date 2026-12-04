"""Replay the donor's whole first-win tape and isolate public top-card information analytically."""
from diagnostics import *
def check():
    root=REPO/"experiments/m1-rep-10a1"
    entry=next(r for r in read(root/"fight-entries.json") if r["floor"]==7)
    fight=read(root/"fights/07.json");tape=[s["physical"] for t in fight["turns"] for s in t["steps"]]
    j=full(entry["seed"],task="C",pct=0,act=1,floor=7,room=entry["room"],enc=entry["enc"],boss=0,open=True,
        prefix=entry["prefix"],force=tape,history_probe=True,measure_prefix=True)
    w,=sim([j],EXE);f,=w["settled"]
    assert [a[1] for a in f["actions"]]==tape and f["hp"]==fight["settled"]["hp"] and f["win"]
    alpha=read(OUT/"formal-seal.json")["alpha"];sc=value();deck=[w["cards"][i] for i in f["deck"]]
    rows=[];possibilities=[]
    for (step,b),p in zip(f["cs"],w["history_probes"]):
        info=details(b,deck,p,sc,alpha)
        row=dict(step=step,next_round=b["round"],**info);rows.append(row)
        if not p.get("groups") or not p["bag"][1] or b["top"]:continue
        n,t=p["bag"];values=[g["value"] for g in row["groups"]]
        # Hypothesize a public reveal of each already plausible card, fixing its current local payoff.
        # No private top card is observed or assigned an outcome label.
        table=[]
        for i,g in enumerate(p["groups"]):
            if not g["middle"] or g["known"]:continue
            shifted=dict(p,groups=[dict(v) for v in p["groups"]],bag=[n-1,t-1])
            shifted["groups"][i].update(known=True,middle=g["middle"]-1)
            eq=best_expectation(shifted,row["raw"],row["pass_value"],values)
            table.append(dict(card=g["card"],previous_p=row["groups"][i]["p"],conditional_p=1,probe=eq,corrected=(1-alpha)*row["raw"]+alpha*eq))
        if len(table)>=2:possibilities.append(dict(step=step,next_round=b["round"],incoming=row["incoming"],unconditioned=row["probe"],conditional=table))
    assert len(rows)==len(f["cs"])==len(w["history_probes"])
    write(OUT/"original-first-win.json",dict(world=w["world"],physical_tape=tape,settlement=f["hp"],win=f["win"],turns=len(fight["turns"]),boundaries=rows,
        naturally_pinned=sum(bool(r["top"]) for r in rows),conditional_top=max(possibilities,key=lambda r:r["incoming"],default=None),
        conditional_top_with_uncertainty=max((r for r in possibilities if any(x["previous_p"]<1-1e-9 for x in r["conditional"])),key=lambda r:r["incoming"],default=None),
        method="Diagnostic counterfactual public top conditional on the observed bag, holding one-card effects fixed; no realized hidden order, no deployment and no labels."))
if __name__=="__main__":check()

