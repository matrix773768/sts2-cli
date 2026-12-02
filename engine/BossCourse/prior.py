"""Recover the other seven archived sampled continuations per selected paired root."""
from common import *
from produce import produce

def main():
    roots=read(WORK/"witness-roots.json.gz")
    seen={(a["root"],a["policy"]["rng"]) for a in read(WORK/"attempts-primary.json.gz")["attempts"]
          if a["policy"]["sample"]}
    tasks=[]
    for row in old("latest")+old("repeats"):
        rid=row["id"]
        if row["sample"] and rid in roots and row["pct"]==100 and (rid,row["rng"]) not in seen:
            tasks.append(("latest","historical-sample",roots[rid],fight(roots[rid],100,row["rng"],True),row))
    assert len(tasks)==52*7
    produce(tasks,"prior-remainder")
if __name__=="__main__":main()
