"""Retest six frozen four-option menus on paired, independent conditions."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from time import perf_counter
import traceback

from run import BASE, PARENT, POLICY, RANK0, ROOT, open_pin, output, pin, read, save, sha
from rank_inventory import read_gzip
import rank_native as native

ROLE = "rep23-rank-0.1-witness"
native.SETS[ROLE] = (2, 36)
EXTRA = ("case-08", 25)


def freeze():
    historical = RANK0/"witness-v1/result.json"
    original = read(historical)
    assert original["valid"] == original["menus"] == 6
    prior = read(PARENT/"archive.json")
    assert prior["policy"] == sha(POLICY)
    old = [read_gzip(r["menu"]) for r in original["records"]]
    assert len({row["menu"]["id"] for row in old}) == 6
    check = {(r["menu"]["review_case"], r["menu"]["floor"]) for r in old}
    assert check == {("case-01", 10), ("case-01", 17), ("case-03", 21), ("case-08", 23), EXTRA, ("case-11", 25)}
    previous = {s["scenario"]["key"] for item in old for s in item["scenarios"]}
    planned, keys = [], set()
    for i, item in enumerate(old):
        root = item["menu"]
        common = list(native.cases(root, ROLE, item["source"], item["pool"]))
        assert len(common) == 144 and not keys.intersection(s["key"] for s in common)
        keys.update(s["key"] for s in common)
        primary = [s for s in common if s["index"] < 32]
        more = [s for s in common if s["index"] >= 32]
        actual = [dict(s,mode="actual") for s in primary if s["index"] < 8] if (
            root["review_case"], root["floor"]) == EXTRA else []
        planned.append(dict(index=i, menu=root, source=item["source"], alternatives=item["alternatives"],
                            pool=item["pool"], previous=original["records"][i], primary=primary,
                            reserves=more, actual=actual))
    assert not keys.intersection(previous)
    return dict(base=BASE, policy=sha(POLICY), inherited=pin(historical), binary=original["binary"],
                verifier=original["proof"], source_ids=sorted(check), keys=ROLE, roots=planned,
                main_battles=sum(len(x["primary"])*4 for x in planned),
                additional_actual_hp_battles=sum(len(x["actual"])*4 for x in planned))


def piece(task):
    identifier, root, requested = task
    start = perf_counter()
    menu = root["menu"]
    observed = native.observations(native.get_lab(), menu)
    assert observed == (root["source"], root["alternatives"], root["pool"])
    compact, evidence = [], []
    for scenario in requested:
        rows, proofs = [], []
        for option, alternative in enumerate(root["alternatives"]):
            lab = native.get_lab()
            try:
                proof, result = native.battle(lab, menu, alternative, scenario, option)
            except (AssertionError, RuntimeError, OSError, KeyError) as error:
                proof = dict(error=repr(error), traceback=traceback.format_exc())
                result = dict(technical=repr(error))
                if isinstance(error, (RuntimeError, OSError)):
                    native.cleanup()
            rows.append(result)
            proofs.append(proof)
        compact.append(dict(scenario=scenario, options=rows))
        evidence.append(dict(scenario=scenario, options=proofs))
    raw = output()/"proofs"/f"{identifier}.json.gz"
    summary = output()/"labels"/f"{identifier}.json.gz"
    native.write_gzip(raw, evidence)
    native.write_gzip(summary, compact)
    eligible = [row["scenario"] for row in compact if all("technical" not in o for o in row["options"])]
    counts = Counter("technical" if "technical" in o else "FULL" for row in compact for o in row["options"])
    return dict(id=identifier, index=root["index"], requested=requested, eligible=eligible,
                counts=counts, labels=pin(summary), proof=pin(raw), seconds=perf_counter()-start)


def chunks(plan, previous):
    if previous is None:
        return [(f'{root["index"]}-{j//8:03}', root, wanted[j:j+8])
                for root in plan["roots"] for wanted in [root["primary"]+root["actual"]]
                for j in range(0,len(wanted),8)]
    eligible = {(record["index"],s["fold"],s["tier"],s["index"]) for record in previous["records"]
                for s in record["eligible"] if s["mode"] == "full"}
    tasks = []
    for root in plan["roots"]:
        for fold in (0,1):
            for tier in ("N","E"):
                missing = 32-sum((root["index"],fold,tier,i) in eligible for i in range(32))
                if missing:
                    needed = [s for s in root["reserves"] if (s["fold"],s["tier"]) == (fold,tier)]
                    assert missing <= len(needed)
                    tasks.append((f'{root["index"]}-reserve-{fold}-{tier}', root, needed[:missing+1]))
    return tasks


def main():
    arg=ArgumentParser(description=__doc__)
    arg.add_argument("--workers",type=int,default=12)
    arg.add_argument("--reserve-from")
    arg.add_argument("--probe",action="store_true")
    args=arg.parse_args()
    start=perf_counter()
    prior_path=ROOT/args.reserve_from/"result.json" if args.reserve_from else None
    prior=read(prior_path) if prior_path else None
    plan=read(open_pin(prior["plan"])) if prior else freeze()
    tasks=chunks(plan,prior)
    if args.probe:
        assert prior is None
        tasks=[(f"probe-{r['index']}",r,[r["primary"][0]]) for r in (plan["roots"][0],plan["roots"][-1])]
    dest=output()
    for directory in ("labels","proofs","runtime"):
        (dest/directory).mkdir()
    save(dest/"plan.json",plan)
    rows=[]
    if tasks:
        with ProcessPoolExecutor(max_workers=args.workers,initializer=native.startup,
                                 initargs=((open_pin(plan["binary"]),open_pin(plan["verifier"])),)) as pool:
            work=[pool.submit(piece,task) for task in tasks]
            for end in as_completed(work):
                row=end.result()
                rows.append(row)
                if len(rows)<=3 or len(rows)%8==0:
                    count=Counter()
                    for rec in rows:
                        count.update(rec["counts"])
                    print(len(rows),len(tasks),dict(count),round(perf_counter()-start,1),flush=True)
    rows.sort(key=lambda r:r["id"])
    save(dest/"result.json",dict(plan=pin(dest/"plan.json"),previous=pin(prior_path) if prior_path else None,
         workers=args.workers,probe=args.probe,wall_s=perf_counter()-start,records=rows))


if __name__=="__main__":
    main()
