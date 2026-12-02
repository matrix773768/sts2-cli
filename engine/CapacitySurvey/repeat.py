"""Repeat independent policy streams and greedy responses on both boundary types."""
from survey import *
from candidates import extract, task, Pool, fingerprint
import shutil

def main():
    chosen={}
    for path in sorted((OUT/"shards").glob("*/*.gz")):
        if len(chosen)==8:break
        for g in gz(path)["groups"]:
            s=g["spec"];key=(s["kind"],s["source"],s["part"])
            if key not in chosen:chosen[key]=g
    assert len(chosen)==8
    tests=[]
    with workers(exe=EXE,scratch=OUT) as w:
        for d in w.dirs:shutil.copyfile(assets.verify(HEAD),d/"demand.json")
        for g in chosen.values():
            s=g["spec"];jobs=[task(s,r["arm"],r["rep"]) for r in g["attempts"]]
            for r,j,row in zip(g["attempts"],jobs,run(w,jobs),strict=True):
                actual=extract(row,s,j,r["arm"],r["rep"],Pool())
                # JSON serialization normalizes tuples in the frozen requirements interface.
                for key in r:
                    assert fingerprint(actual[key])==fingerprint(r[key]),(s["world"],r["arm"],r["rep"],key)
            tests.append(dict(world=s["world"],kind=s["kind"],part=s["part"],source=s["source"],repeats=len(jobs)))
    save(RESULT/"repeat-acceptance.json",tests)

if __name__=="__main__": main()
