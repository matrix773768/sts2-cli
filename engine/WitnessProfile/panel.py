from settings import *
from collections import defaultdict
from reserve import groups_for,read_checkpoint,NIGHT

def main():
    groups=groups_for(read_checkpoint(NIGHT/"latest.pt")["state"],final_bank=True)
    pools=defaultdict(list)
    for g in groups.values():
        for rows in g.values():
            for r in rows:pools[r["act"],r["room"]].append(r)
    lib=json.loads((REPO/"experiments/m1-rep-7b/library.json").read_bytes())["worlds"]
    lock=json.loads(assets.resolve("experiment-logs/rep7b1-night-final-01/lock.json").read_bytes())
    held=set(lib["dev"]+lib["confirm"]+lock["full"]+lock["donors"]+[84700000,84700012])
    for name in ("panel","panel-rare"):held.update(r["seed"] for r in read(REPO/f"experiments/m1-rep-6b/{name}.json.gz"))
    selected=[];seen=set()
    for (act,room),rows in sorted(pools.items()):
        if room not in ("Monster","Normal","Elite","Boss"):continue
        candidates=sorted((r for r in rows if r["seed"] not in held),key=lambda r:(len(r["prefix"]),r["id"]))
        n=16
        for i in range(n):
            ix=(2*i+1)*len(candidates)//(2*n)
            for off in range(len(candidates)):
                r=candidates[(ix+off)%len(candidates)]
                if r["seed"] not in seen:break
            else:continue
            seen.add(r["seed"]);selected.append(r)
    print({str(k):len(v) for k,v in pools.items()},len(selected),flush=True)
    assert len(selected)>=128 and all(r["seed"] not in held for r in selected)
    import random
    random.Random(90101).shuffle(selected)
    write(OUT/"panel.json.gz",selected)
if __name__=="__main__":main()
