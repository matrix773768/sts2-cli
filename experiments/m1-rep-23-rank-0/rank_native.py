"""Produce indivisible card-reward menus with independent FULL evidence."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import os
from multiprocessing.util import Finalize
from time import perf_counter
import traceback

import orjson

from rank_job import ASSET, HISTORY, ROOT, open_pin, output, pin, read, save
from rank_inventory import read_gzip
from rank_plans import key
from act2_query import Standard
from native22 import p
from official20 import ARM

INVENTORY = ("deck", "instances", "relics", "native_counters", "potions", "potion_slots",
             "belt", "hp", "max", "gold", "act", "floor", "monster_visits", "elite_visits", "ascension")
SETS = {"pilot": (1, 4), "train": (1, 4), "dev": (2, 8), "confirm": (2, 8),
        "witness": (1, 4), "boss": (2, 4)}
LAB = None
PINS = None
GENERATION = 0


class OutsideContract(ValueError):
    pass


def equal(a, b, fields):
    for field in fields:
        assert a[field] == b[field], field


def get_lab():
    global GENERATION, LAB
    if LAB is None:
        GENERATION += 1
        dest = output()/"runtime"/str(os.getpid())/str(GENERATION)
        dest.mkdir(parents=True)
        LAB = Standard(dest, *PINS)
        LAB.check.meters = False
    return LAB


def cleanup():
    global LAB
    if LAB is not None:
        current = LAB
        LAB = None
        try:
            current.close()
        except OSError as err:
            print("native stream close", type(err).__name__, str(err), flush=True)


def startup(paths):
    global PINS
    PINS = paths
    Finalize(None, cleanup, exitpriority=100)


def observations(lab, menu):
    tapes = [menu["tape"], *(menu["tape"] + [option] for option in range(4))]
    values = lab.check.check([p.full(menu["seed"], outer_inspect=tape) for tape in tapes])
    if any(not isinstance(row.get("outer_inspect"), dict) for row in values):
        raise OutsideContract("post-reward inspector did not return a live outside root")
    first, *alternatives = [row["outer_inspect"] for row in values]
    assert first["public"]["legal"] == menu["actions"] and first["public"]["mask"] is None
    assert "diagnostic_auxiliary_actions" not in menu or menu["cohort"] == "witness"
    before = first["source"]
    equal(before, menu["public"], INVENTORY)
    if before["act"] == 2:
        assert before["region"] == "HIVE" and before["weak_limit"] == 2
    sources = []
    for i, item in enumerate(alternatives):
        src = item["source"]
        added = menu["cards"][i]
        if src["deck"] != before["deck"] + ([added] if added else []):
            raise OutsideContract(f"branch {i} changes the deck outside its single-card projection")
        if src["instances"][:len(before["instances"])] != before["instances"]:
            raise OutsideContract(f"branch {i} changes original instance identities")
        changed = [k for k in INVENTORY[2:] if before[k] != src[k]]
        if changed:
            raise OutsideContract(f"branch {i} changes persistent state {changed}")
        assert len(src["instances"]) == len(src["deck"])
        equal(first, item, ("pool",))
        sources.append(src)
    return before, sources, first["pool"]


def cases(menu, role, before, pool):
    folds, width = SETS[role]
    room = "weak" if before["monster_visits"] < (2 if before["act"] == 2 else 3) else "normal"
    allowed = {"N": sorted(set(pool[room])), "E": sorted(set(pool["elite"]))}
    modes = ("full", "actual") if role in ("dev", "confirm") and menu.get("actual_hp_test") else ("full",)
    if role == "boss":
        assert pool["boss"] == before["boss"] and before["boss"]
        allowed = {"Boss": [before["boss"]]}
    for mode in modes:
        for fold in range(folds):
            for tier, catalogue in allowed.items():
                assert catalogue
                for index in range(width):
                    encounter = int.from_bytes(key(role, menu["id"], fold, tier, index, "encounter"), "little")
                    root = int.from_bytes(key(role, menu["id"], fold, tier, index, "world")[:8], "little")
                    yield dict(fold=fold, tier=tier, index=index, mode=mode, key=root,
                               room=room.title() if tier == "N" else {"E": "Elite", "Boss": "Boss"}[tier],
                               encounter=catalogue[encounter % len(catalogue)])


def battle(lab, menu, src, scenario, option):
    q = dict(act2_standard=menu["act"] == 2, prefix=menu["tape"] + [option],
             enc=scenario["encounter"], hp=scenario["mode"], key=scenario["key"],
             rep22_progress=True)
    begin = perf_counter()
    world, info = lab.collect_battle(menu["seed"], q, ARM)
    proof = lab.prove_battle(menu["seed"], q, ARM, world, info)
    equal(src, proof["entry"]["source"], INVENTORY)
    h = src["max"] if scenario["mode"] == "full" else src["hp"]
    assert proof["entry"]["entry_hp"] == h and proof["entry"]["room"] == scenario["room"]
    if not proof["verified"]:
        return proof, dict(technical=proof["status"], seconds=perf_counter()-begin)
    won = "Boss1Clear" if menu["act"] == 1 and scenario["tier"] == "Boss" else "BattleVictory"
    assert proof["status"] == (won if proof["win"] else "Death"), proof["status"]
    before, after = proof["entry"]["entered"], proof["after"]
    tails = [{k: (v, active) for k, v, active in inv["native_counters"]}.get("LizardTail")
             for inv in (before, after)]
    revived = tails[0] in ((0, True), (None, True)) and tails[1] is not None and tails[1][0] == 1
    active = proof["fight"]["potions"]
    assert isinstance(active, (int, list)), type(active)
    y = proof["hp"] if proof["win"] else 0
    assert isinstance(y, int) and y >= 0
    return proof, dict(h=h, Y=y, L=h-y, death=int(not proof["win"]),
                       potions=len(active) if isinstance(active, list) else active,
                       fairy=before["potions"].count("FairyInABottle")-after["potions"].count("FairyInABottle"),
                       lizard=int(revived), actions=len(proof["actions"]), short_verified=proof["short_verified"],
                       seconds=perf_counter()-begin, native_s=proof["seconds"], proof_s=proof["proof_s"],
                       terminal=proof["status"], enemies=proof["actual_proof"].get("ov_enemies"))


def write_gzip(path, value):
    temporary = path.with_suffix(path.suffix+".writing")
    temporary.write_bytes(gzip.compress(orjson.dumps(value), compresslevel=1))
    temporary.replace(path)


def receipt(path, index, item, elapsed):
    total = Counter("technical" if "technical" in c else "full"
                    for scenario in item["scenarios"] for c in scenario["options"])
    menu = item["menu"]
    return dict(index=index, id=menu["id"], act=menu["act"], valid=item["valid_full"],
                valid_actual=item["valid_actual"], technical=item.get("technical"), excluded=item.get("excluded"),
                battles=dict(total), seconds=elapsed, menu=pin(path), proof=item["proof"])


def run_one(task):
    index, role, menu = task
    start = perf_counter()
    path = output()/"menus"/f"{index:04d}.json.gz"
    archive = output()/"proofs"/f"{index:04d}.json.gz"
    item = dict(menu=menu, role=role, eligible=False, scenarios=[])
    evidence = []
    running = None
    try:
        lab = get_lab()
        before, alternatives, pool = observations(lab, menu)
        item.update(source=before, alternatives=alternatives, pool=pool, eligible=True)
        for scenario in cases(menu, role, before, pool):
            compact, raw = [], []
            for option, alternative in enumerate(alternatives):
                running = dict(scenario=scenario, option=option)
                proof, summary = battle(lab, menu, alternative, scenario, option)
                raw.append(proof)
                compact.append(summary)
            evidence.append(dict(scenario=scenario, options=raw))
            item["scenarios"].append(dict(scenario=scenario, options=compact))
    except OutsideContract as err:
        item.update(eligible=False, excluded=str(err))
    except Exception as err:
        item.update(technical=repr(err), traceback=traceback.format_exc(), unfinished=running)
        print(role, index, menu["id"], type(err).__name__, str(err), flush=True)
        if isinstance(err, (RuntimeError, OSError)):
            cleanup()
    folds, width = SETS[role]
    expected = folds*width*(1 if role == "boss" else 2)
    for mode in ("full", "actual"):
        selected = [s for s in item["scenarios"] if s["scenario"]["mode"] == mode]
        item[f"valid_{mode}"] = item["eligible"] and len(selected) == expected and all(
            "technical" not in c for s in selected for c in s["options"])
    write_gzip(archive, evidence)
    item["proof"] = pin(archive)
    item["service_s"] = perf_counter()-start
    write_gzip(path, item)
    return receipt(path, index, item, item["service_s"])


def resume(config, assigned, attempts):
    accepted = {}
    for attempt in attempts:
        folder = ROOT/attempt
        previous = read(folder/"config.json")
        equal(config, previous, ("role", "plan", "cohort", "binary", "proof", "conditions"))
        assert previous.get("weight_seal") == config.get("weight_seal")
        jobs = [read(p) for p in (folder/"jobs").glob("*.json")]
        assert jobs and all(j["active_after"] == 0 for j in jobs), "Resume requires drained workers"
        for path in sorted((folder/"menus").glob("*.json.gz")):
            index = int(path.name.split(".", 1)[0])
            if index not in assigned:
                continue
            try:
                item = read_gzip(pin(path))
            except (OSError, EOFError, orjson.JSONDecodeError) as err:
                print("native resume discarded incomplete compact record", attempt, index, str(err), flush=True)
                continue
            assert item["menu"] == assigned[index]
            fully_usable = item["valid_full"] and (not item["menu"].get("actual_hp_test") or
                                                   item["valid_actual"] or config["role"] == "boss")
            if fully_usable or item.get("excluded"):
                open_pin(item["proof"])
                accepted[index] = receipt(path, index, item, item.get("service_s"))
    return accepted


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("plan")
    parser.add_argument("role", choices=SETS)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--count", type=int)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--resume-from", nargs="+", default=[])
    parser.add_argument("--seal", help="Completed training run, required for formal confirmation and Boss diagnosis")
    args = parser.parse_args()
    start = perf_counter()
    folder = output()
    for name in ("menus", "proofs", "runtime"):
        (folder/name).mkdir()
    plan_file = ROOT/args.plan/"result.json"
    plan = read(plan_file)
    source = plan["plan"][args.role]
    rows = read_gzip(source)
    records = dict(list(enumerate(rows))[args.start:][:args.count])
    assert records
    seal = None
    if args.role in {"confirm", "boss"}:
        assert args.seal, "Freeze all three development points before reading confirmation labels"
        seal_path = ROOT/args.seal/"result.json"
        weights = read(seal_path)
        assert len(weights["best"]) == 3 and weights["train"] and weights["dev"]
        seal = pin(seal_path)
    native = HISTORY/"native-query-v4/artifact.json"
    progress = ASSET/"experiment-logs/rep22-act2-1/hive-progress-v1/artifact.json"
    binary = read(native)["binary"]
    proof = read(progress)["binary"]
    config = dict(role=args.role, plan=pin(plan_file), cohort=source, native=pin(native), inspector=pin(progress),
                  binary=binary, proof=proof, menus=len(records), workers=args.workers, start=args.start,
                  conditions=list(SETS[args.role]), verification="FULL", weight_seal=seal,
                  resumed_from=[pin(ROOT/name/"config.json") for name in args.resume_from])
    save(folder/"config.json", config)
    found = resume(config, records, args.resume_from)
    remaining = [(i, args.role, r) for i, r in records.items() if i not in found]
    reused = len(found)
    done = list(found.values())
    if remaining:
        with ProcessPoolExecutor(max_workers=args.workers, initializer=startup,
                                 initargs=((open_pin(binary), open_pin(proof)),)) as pool:
            for record in pool.map(run_one, remaining):
                done.append(record)
                if len(done)-reused <= 4 or len(done) % 8 == 0:
                    print(args.role, len(done), len(records), "valid", sum(x["valid"] for x in done),
                          "FULL", sum(r["battles"].get("full", 0) for r in done),
                          "wall", round(perf_counter()-start, 1), flush=True)
    totals = dict(sum((Counter(r["battles"]) for r in done), Counter()))
    save(folder/"result.json", dict(**config, valid=sum(r["valid"] for r in done),
                                   valid_actual=sum(r["valid_actual"] for r in done),
                                   battles=totals, reused_menus=reused, wall_s=perf_counter()-start,
                                   records=sorted(done, key=lambda r:r["index"])))


if __name__ == "__main__":
    main()
