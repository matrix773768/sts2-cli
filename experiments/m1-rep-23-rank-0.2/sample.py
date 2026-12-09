"""Couple unopened native keys, then run ordinary Query and FULL independently."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import lru_cache
from itertools import permutations
import ctypes
from ctypes import wintypes
import subprocess
from time import perf_counter, process_time

import orjson

from run import ROOT, SLOTS, open_pin, output, pin, read, save
import rank_native as native

OPENER = None


def startup(paths, opener):
    global OPENER
    native.startup(paths)
    OPENER = opener


def process_cpu(process):
    if process is None:
        return 0.0
    created, exited, kernel, user = (wintypes.FILETIME() for _ in range(4))
    get_times = ctypes.WinDLL("kernel32", use_last_error=True).GetProcessTimes
    get_times.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)]*4
    ok = get_times(int(process._handle), ctypes.byref(created), ctypes.byref(exited),
                   ctypes.byref(kernel), ctypes.byref(user))
    if not ok:
        raise ctypes.WinError(ctypes.get_last_error())
    return sum((t.dwHighDateTime << 32) | t.dwLowDateTime for t in (kernel,user))/1e7


def battle_cpu(lab):
    return process_time(),process_cpu(lab.lab.proc),process_cpu(lab.check.proc)


def battle(lab, menu, branch, scenario, option):
    start = battle_cpu(lab)
    proof, result = native.battle(lab,menu,branch,scenario,option)
    python, collector, verifier = tuple(a-b for a,b in zip(battle_cpu(lab),start,strict=True))
    result.update(cpu_s=python+collector+verifier,collector_cpu_s=collector,proof_cpu_s=verifier,
                  python_cpu_s=python)
    return proof,result


def openings(menu, candidates, blocks):
    payload = b"".join(orjson.dumps(dict(seed=menu["seed"],
                  template=dict(act2_standard=menu["act"]==2,prefix=menu["tape"]+[i],hp="full"),
                  blocks=[dict(enc=s["enc"],keys=s["keys"]) for s in blocks])) + b"\n"
                  for i in range(len(candidates)))
    start = perf_counter()
    with subprocess.Popen([str(OPENER)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE) as process:
        stdout, stderr = process.communicate(payload)
        cpu_s = process_cpu(process)
    if process.returncode:
        raise RuntimeError(stderr.decode(errors="replace"))
    rows = [orjson.loads(line) for line in stdout.splitlines()]
    assert len(rows) == len(candidates) and all(len(r.get("rows",[])) == len(blocks) for r in rows), rows[:1]
    return rows, cpu_s, perf_counter()-start


def opening_order(row, size):
    order = tuple(i for part in ("hand","draw") for i in row[part] if i is not None and i < size)
    assert len(set(order)) == len(order)
    bits = reverse = 0
    for pos, i in enumerate(order):
        for j in order[pos+1:]:
            if i < j:
                bits |= 1 << (i*size+j)
            else:
                reverse |= 1 << (j*size+i)
    return set(i for i in row["hand"] if i is not None and i<size), bits, reverse


def features(a, b):
    hand = len(a[0] & b[0])
    same = ((a[1] & b[1]) | (a[2] & b[2])).bit_count()
    different = ((a[1] & b[2]) | (a[2] & b[1])).bit_count()
    return hand, same, different


def matching(slots, skip, size, audit):
    vectors = [[opening_order(row,size) for row in option] for option in slots]
    adds = [i for i in range(4) if i!=skip]
    weight = 1 + SLOTS*len(adds)*size*(size-1)//2
    score = [[sum(weight*triple[0]+triple[1]
                  for triple in (features(vectors[skip][i],vectors[c][j]) for c in adds))
              for j in range(SLOTS)] for i in range(SLOTS)]

    @lru_cache(None)
    def best(used):
        i = used.bit_count()
        if i == SLOTS:
            return 0, ()
        answer = (-1, ())
        for j in range(SLOTS):
            if used & (1 << j):
                continue
            rest, path = best(used | (1 << j))
            if score[i][j] + rest > answer[0]:
                answer = score[i][j]+rest, (j,*path)
        return answer

    value, mapping = best(0)
    identity = sum(score[i][i] for i in range(SLOTS))
    assert sorted(mapping) == list(range(SLOTS)) and value >= identity
    if audit:
        assert value == max(sum(score[i][j] for i,j in enumerate(p)) for p in permutations(range(SLOTS)))
    return mapping, vectors, score, identity, value


def sample_root(task):
    root, phase = task
    sampled = perf_counter()
    menu, alternatives, pool = (root[k] for k in ("menu","alternatives","pool"))
    lab = native.get_lab()
    assert native.observations(lab,menu)==(root["source"],alternatives,pool)
    blocks = root[phase]
    snapshots, open_cpu, open_s = openings(menu, alternatives, blocks)
    skip, = (i for i,c in enumerate(menu["cards"]) if c is None)
    size = len(root["source"]["instances"])
    assert all(len(a["instances"])==size+(i!=skip) for i,a in enumerate(alternatives))
    cases = []
    matching_cpu = process_time()
    for ordinal, block in enumerate(blocks):
        slots = [r["rows"][ordinal] for r in snapshots]
        mapping, vectors, score, identity, value = matching(slots,skip,size,phase=="pilot" and ordinal<2)
        i = block["slot"]
        slots_for = dict(native=[i]*4, coupled=[i if c==skip else mapping[i] for c in range(4)])
        m = {}
        for name, chosen in slots_for.items():
            m[name] = dict(pair=[features(vectors[a][chosen[a]],vectors[b][chosen[b]])
                                 for a in range(4) for b in range(a+1,4)],
                           positions=[next(((zone,data[zone].index(size))
                                            for zone in ("hand","draw","discard","exhaust")
                                            if size in data[zone]),("other",None))
                                      if c!=skip else None for c,data in
                                      enumerate([slots[k][s] for k,s in enumerate(chosen)])])
        cases.append(dict(block=block, mapping=mapping, score=score, identity=identity, optimum=value,
                          chosen=slots_for, metrics=m))
    matching_cpu = process_time()-matching_cpu
    result, proofs = [], []
    physical = Counter()
    for ordinal, item in enumerate(cases):
        block = item["block"]
        rows, verified = {}, {}
        for treatment, chosen in item["chosen"].items():
            rows[treatment], verified[treatment] = [], []
            for c,s in enumerate(chosen):
                world = c,s
                if treatment=="coupled" and s==item["chosen"]["native"][c]:
                    compact, detail = rows["native"][c], verified["native"][c]
                    physical["shared"]+=1
                else:
                    scenario = dict(mode="full", room=block["room"], tier=block["tier"],
                                    encounter=block["enc"], key=block["keys"][s])
                    try:
                        detail, compact = battle(native.get_lab(),menu,alternatives[c],scenario,c)
                        actual = detail["entry"]["initial"]["board"]["hand"]
                        assert actual == snapshots[c]["rows"][ordinal][s]["initial"], "opening receipt mismatch"
                    except (AssertionError,RuntimeError,OSError,KeyError) as error:
                        compact = dict(technical=repr(error))
                        detail = dict(error=repr(error), scenario=scenario, option=c)
                        if isinstance(error,(RuntimeError,OSError)):
                            native.cleanup()
                    physical["technical" if "technical" in compact else "FULL"]+=1
                verified[treatment].append(detail)
                rows[treatment].append(compact)
        result.append(dict(item, arms=rows))
        proofs.append(dict(block=block, chosen=item["chosen"], arms=verified))
    paths = {k:output()/k/f"{root['index']:02}.json.gz" for k in ("openings","labels","proofs")}
    native.write_gzip(paths["openings"],snapshots)
    native.write_gzip(paths["labels"],result)
    native.write_gzip(paths["proofs"],proofs)
    return dict(index=root["index"], menu=menu["id"], group=root["group"], counts=dict(physical),
                openings=len(blocks)*4*SLOTS, recoveries=len(alternatives), open_cpu_s=open_cpu,
                open_wall_s=open_s, recover_s=sum(s["recover_ns"] for s in snapshots)/1e9,
                matching_cpu_s=matching_cpu, wall_s=perf_counter()-sampled,
                files={k:pin(v) for k,v in paths.items()})


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("pilot","formal"))
    parser.add_argument("plan")
    parser.add_argument("build")
    parser.add_argument("--pilot")
    parser.add_argument("--workers",type=int,default=12)
    args = parser.parse_args()
    plan_file = ROOT/args.plan/"plan.json"
    build_file = ROOT/args.build/"artifact.json"
    plan, build = read(plan_file), read(build_file)
    if args.phase=="formal":
        assert args.pilot
        gate = read(ROOT/args.pilot/"result.json")
        assert gate["phase"]=="pilot" and gate["passed"] and gate["plan"]==pin(plan_file) and gate["build"]==pin(build_file)
    for path in ("openings","labels","proofs","runtime"):
        (output()/path).mkdir()
    roots = [r for r in plan["roots"] if args.phase in r]
    start = perf_counter()
    received, counts = [], Counter()
    with ProcessPoolExecutor(max_workers=args.workers, initializer=startup,
                         initargs=((open_pin(plan["binary"]),open_pin(plan["verifier"])),open_pin(build["binary"]))) as workers:
        jobs = [workers.submit(sample_root,(r,args.phase)) for r in roots]
        for fut in as_completed(jobs):
            row = fut.result()
            received.append(row)
            counts.update(row["counts"])
            print(row["index"], row["group"], len(received), len(roots), dict(counts),
                  round(perf_counter()-start,2),flush=True)
    received.sort(key=lambda r:r["index"])
    save(output()/"result.json",dict(phase=args.phase, plan=pin(plan_file), build=pin(build_file),
         wall_s=perf_counter()-start, workers=args.workers, counts=dict(counts), records=received,
         passed=len(received)==len(roots) and not counts["technical"]))


if __name__=="__main__":
    main()
