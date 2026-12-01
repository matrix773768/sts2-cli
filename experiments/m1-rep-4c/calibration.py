"""Unforced rollouts estimate V under its own continuation contract."""
from run import *
if __name__=="__main__":
    roots=read(HERE/"roots.json")
    stage("unforced",[dict(seed=r["seed"],arm=arm,prefix=r["prefix"],sample=True,rng=731000000+r["id"]*100+rep,
        root_id=r["id"],rep=rep,compact=True) for r in roots["actions"] for rep in range(16) for arm in ("BB",roots["continuation"])])
