"""Uniform precision extension for all primary classes, independent of effect sign."""
from run import *
if __name__=="__main__":
    roots=[r for r in read(HERE/"roots.json")["actions"] if r["category"] in ("gold","rest","card")]
    base=lambda r,rep,arm:dict(seed=r["seed"],arm=arm,prefix=r["prefix"],sample=True,rng=731000000+r["id"]*100+rep,root_id=r["id"],rep=rep,compact=True)
    stage("continuations-more",[dict(base(r,rep,arm),forced=act) for r in roots for rep in range(16,64) for arm in ("BB","FF") for act in r["ids"]])
    stage("unforced-more",[base(r,rep,arm) for r in roots for rep in range(16,64) for arm in ("BB","FF")])
