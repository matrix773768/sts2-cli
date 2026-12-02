"""Select one nine-slot mixture exclusively on development roots."""
from collections import Counter
from joint import *
from coverage import frontier

def cells(rr):
    return {(r["boundary"],r["damage"],r["loss"]) for r in rr if r["alive"]}

def mixed(g,policy,ordinary):
    offset=int(stable("mix-diagonal",g["world"])[:8],16)%3
    diag={3*i+((i+offset)%3) for i in range(3)}
    guided=diag if ordinary==6 else set(range(9))-diag
    return sorted((r for r in g["attempts"] if (r["arm"]==policy and r["rep"] in guided) or
                   (r["arm"]=="B" and r["rep"] not in guided)),key=lambda r:r["rep"])

def select():
    scores={};dev=[]
    files=sorted((OUT/"dev").glob("*.gz"))
    for path in files:dev.extend(gz(path)["groups"])
    assert len(dev)==128
    for arm in "DF":
        for ordinary in (6,3):
            new=routes=0
            for g in dev:
                obs=g["attempts"];base=cells(r for r in obs if r["arm"]=="A")
                front=frontier(cells(r for r in obs if r["arm"]!="G"))
                rr=mixed(g,arm,ordinary)
                assert len(rr)==len({r["rep"] for r in rr})==9
                new+=len((cells(rr)&front)-base);routes+=len({r["route"] for r in rr})
            scores[arm+str(ordinary)]=[new,routes]
    winner=max(scores,key=scores.get)
    save(RESULT/"mix-lock.json",dict(winner=winner,ordinary=int(winner[1]),guided=winner[0],scores=scores,
        frozen_unix=time.time(),dev_count=len(dev),dev_hash=stable(sorted(g["world"] for g in dev)),
        grid_contract_sha256=assets.sha(RESULT/"grid-lock.json"),source_sha256=assets.sha(Path(__file__))))
if __name__=="__main__":select()
