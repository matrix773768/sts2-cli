"""Build reproducibly blinded natural roots or new confirmation panels."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import time

from learn_paths import CONFIRM_HARD,CONFIRM_NATURAL,OUT,PINS,RAW,ROOMS,TRAIN,bind,clock,deadline,delta,pinned,read,save,seal,sha
from hard_paths import REPO

SPECS={"train":(TRAIN,8192),"confirm-hard":(CONFIRM_HARD,256),"confirm-natural":(CONFIRM_NATURAL,0)}
WAVE=256


def source(stage):
    from pipeline import p
    p.native.LOG=p.wire.LOG=RAW
    (start,cap),quota=SPECS[stage]
    end=deadline("LEARN_RESEARCH_END" if stage=="train" else "LEARN_CONFIRM_END")
    historical=read(REPO/"experiments/m1-rep-12h-night/protocol.json")
    previous=[*historical["splits"].values(),(4294800000,10016),(4294900000,4096),(4294910000,64)]
    assert start+cap<2**32
    assert all(start>=a+n or start+cap<=a for a,n in previous)
    assert all(start>=a+n or start+cap<=a for (a,n),_ in SPECS.values() if (a,n)!=(start,cap))
    if stage!="train":
        assert (OUT/"confirmation-admission.json").exists()
        admission=read(OUT/"confirmation-admission.json")
        assert admission["qualified"]
    teacher=pinned(PINS["greedy"])
    for k in ("combat","card_rewards","outside","outside_metadata"):
        pinned(PINS[k])
    policy=seal(OUT/(stage+"-source-policy.json"),dict(stage=stage,start=start,cap=cap,quota=quota,
        wave=WAVE,shard=8,source=PINS["greedy"],combat=PINS["combat"],
        order="full seed-ordered waves until both room quotas; uniform SHA256 rank of room and physical entrance",
        natural="all naturally occurring settled fights",source_identity="frozen U5313/B-XL@32000/REP-5"))
    target=OUT/(stage+"-panel.json.gz")
    if target.exists():
        print("Frozen",stage,sha(target),flush=True)
        return
    import threading
    local=threading.local()
    folder=RAW/"sources"/stage
    folder.mkdir(parents=True,exist_ok=True)

    def block(first):
        dest=folder/f"{first}.json.gz"
        if not hasattr(local,"outside"):
            local.outside=p.native.scorer()
        seeds=list(range(first,min(first+8,start+cap)))
        if not dest.exists():
            full=p.sim([p.full(x,infer=True,extended=True) for x in seeds],teacher,local.outside)
            compact=[p.native.compact(w) for w in full]
            proof=p.tape_audit.verify(compact,p.AUDIT)
            assert len(proof)==len(compact)==len(seeds)
            save(dest,dict(worlds=compact,proof=proof))
        data=read(dest)
        assert [w["world"] for w in data["worlds"]]==seeds==[a["world"] for a in data["proof"]]
        candidates=[]
        gc=Counter()
        statuses=Counter()
        for wi,w in enumerate(data["worlds"]):
            statuses[w["status"]]+=1
            for fi,f in enumerate(w["settled"]):
                room=f["room"]
                gc[room]+=1
                if quota and room not in ROOMS:
                    continue
                step=f["entry_step"]
                k=(w["world"],step)
                tag=hashlib.sha256(f"REP12J/{stage}/{room}/{k[0]}/{step}".encode()).digest()
                candidates.append((tag,k,room,first,wi,fi))
        return bind(dest),candidates,dict(gc),dict(statuses)

    t=clock()
    refs=[]
    counts=Counter()
    status=Counter()
    entries=[]
    with ThreadPoolExecutor(14) as pool:
        for wave in range(start,start+cap,WAVE):
            if time.time()+30>=end:
                print("Stopped before the next complete source wave",counts,flush=True)
                break
            for pin,rows,c,states in pool.map(block,range(wave,min(wave+WAVE,start+cap),8)):
                refs.append(pin)
                entries.extend(rows)
                counts.update(c)
                status.update(states)
            save(OUT/f"{stage}-source-progress.json",dict(policy=policy,counts=dict(counts),status=dict(status),
                                                          sources=refs,wall=delta(t,clock())))
            print(stage,sum(status.values()),dict(counts),flush=True)
            if all(counts[r]>=quota for r in ROOMS):
                break
    if quota:
        assert min(counts[r] for r in ROOMS)>=quota,(stage,counts)
        selections={r:sorted(x for x in entries if x[2]==r)[:quota] for r in ROOMS}
    else:
        assert sum(status.values())==cap
        selections={"Natural":sorted(entries,key=lambda x:x[1])}
    assert quota or selections["Natural"]
    source_ids={int(pin["path"].rsplit("/",1)[-1].split(".")[0]):i for i,pin in enumerate(refs)}
    chosen={}
    for r,rows in selections.items():
        chosen[r]=[dict(seed=k[0],offset=k[1],source=source_ids[first],world_index=wi,fight_index=fi)
                   for _,k,_,first,wi,fi in rows]
        assert len({(x["seed"],x["offset"]) for x in chosen[r]})==len(rows)
    save(target,dict(policy=policy,stage=stage,counts=dict(counts),status=dict(status),sources=refs,
                     panels=chosen,work=delta(t,clock())))
    print("Frozen",stage,sha(target),sum(len(x) for x in chosen.values()),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=SPECS)
    source(p.parse_args().stage)
