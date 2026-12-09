"""Independent native K32 reference on two public-stage menus per region."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from hashlib import sha256
from time import perf_counter

from run import ROOT, open_pin, output, pin, read, save
from rank_inventory import read_gzip
import rank_native as native

DOMAIN = "REP-23-RANK-0.2/reference-native/v1"


def key(menu,tier,i,kind,attempt=0):
    atom = f"{DOMAIN}|{menu}|{tier}|{i}|{kind}|{attempt}"
    return int.from_bytes(sha256(atom.encode()).digest()[:8],"little")


def realize(root):
    menu,src,pool=(root[k] for k in ("menu","source","pool"))
    ordinary = "weak" if src["monster_visits"] < (2 if menu["act"]==2 else 3) else "normal"
    for tier, room in (("N",ordinary),("E","elite")):
        encounter=sorted(set(pool[room]))
        upper=(1<<64)//len(encounter)*len(encounter)
        for i in range(32):
            attempt=0
            draw=key(menu["id"],tier,i,"enc",attempt)
            while draw>=upper:
                attempt+=1
                draw=key(menu["id"],tier,i,"enc",attempt)
            yield dict(tier=tier,room=room.title(),mode="full",fold=i//16,index=i%16,
                      encounter=encounter[draw%len(encounter)],key=key(menu["id"],tier,i,"world"))


def piece(root):
    start=perf_counter()
    menu,src,options,pool = (root[k] for k in ("menu","source","alternatives","pool"))
    assert native.observations(native.get_lab(),menu)==(src,options,pool)
    labels, proofs = [], []
    for scenario in root["reference"]:
        evidence, totals=zip(*(native.battle(native.get_lab(),menu,branch,scenario,c)
                              for c,branch in enumerate(options)),strict=True)
        labels.append(dict(scenario=scenario,options=totals))
        proofs.append(dict(scenario=scenario,options=evidence))
    path=output()/"labels"/f"{root['index']:02}.json.gz"
    raw=output()/"proofs"/path.name
    native.write_gzip(path,labels)
    native.write_gzip(raw,proofs)
    counts=Counter("technical" if "technical" in c else "FULL" for r in labels for c in r["options"])
    return dict(index=root["index"],id=menu["id"],labels=pin(path),proof=pin(raw),
                counts=counts,wall_s=perf_counter()-start)


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("plan")
    cli.add_argument("--workers",type=int,default=6)
    args=cli.parse_args()
    start=perf_counter()
    source=ROOT/args.plan/"plan.json"
    plan=read(source)
    by_region={}
    for r in plan["roots"]:
        if r["group"]=="natural":
            by_region.setdefault(r["coverage"]["region"],[]).append(r)
    roots=[]
    for sites in by_region.values():
        first=next(r for r in sites if r["coverage"]["stage"]=="early")
        last=next(r for r in reversed(sites) if r["coverage"]["stage"]=="late")
        roots.extend(dict(r,reference=list(realize(r))) for r in (first,last))
    used={i for r in plan["roots"] for f in ("pilot","formal") for b in r.get(f,[]) for i in b["keys"]}
    for r in roots:
        used.update(s["scenario"]["key"] for s in read_gzip(r["ref"])["scenarios"])
    keys=[s["key"] for r in roots for s in r["reference"]]
    assert len(keys)==len(set(keys)) and not set(keys)&used
    selected=output()/"plan.json"
    save(selected,dict(source=pin(source),roots=roots,domain=DOMAIN))
    for d in ("labels","proofs","runtime"):
        (output()/d).mkdir()
    done=[]
    with ProcessPoolExecutor(max_workers=args.workers,initializer=native.startup,
            initargs=((open_pin(plan["binary"]),open_pin(plan["verifier"])),)) as executor:
        futures=[executor.submit(piece,r) for r in roots]
        for available in as_completed(futures):
            done.append(available.result())
            print(len(done),len(roots),done[-1]["id"],done[-1]["counts"],flush=True)
    counts=Counter()
    for r in done:
        counts.update(r["counts"])
    save(output()/"result.json",dict(plan=pin(selected),records=sorted(done,key=lambda r:r["index"]),
        domain=DOMAIN,passed=not counts["technical"] and counts["FULL"]==len(keys)*4,
        counts=counts,wall_s=perf_counter()-start))


if __name__=="__main__":
    main()
