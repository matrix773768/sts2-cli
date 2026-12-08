"""Evaluate prescribed menus with paired fixed keys and independent physical proofs."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from multiprocessing.util import Finalize
from time import perf_counter, time
import traceback

from chance_design import DRAWS, DOSES, development, is_b, retain, room, sample
from chance_paths import OUT, RAW, cutoff, pin, read, save
from chance_runtime import POLICIES, Runtime
from guard import cpu


def matches(short, full):
    if not short.get("verified") or not full.get("verified"):
        return False
    prefix = short["actions"]
    return (prefix == full["actions"][:len(prefix)] and short.get("first_c") == full.get("first_c")
            and ("hp" not in short or short["hp"] == full["hp"]))


def experiment(runtime, root, folder, draws):
    started = perf_counter()
    base = folder / root["id"].replace(":", "-")
    frozen = base.with_suffix(".menu.json.gz")
    public, menu, clock = runtime.fixed_menu(root)
    assert is_b(menu) and "chosen" not in menu
    selection = retain(menu)
    design = dict(root=root, public=public, menu=menu, retain=selection, draws=draws,
                  short_doses=DOSES, clock=clock)
    if frozen.exists():
        assert {k:v for k,v in read(frozen).items() if k!="clock"} == {k:v for k,v in design.items() if k!="clock"}
    else:
        save(frozen, design)
    incumbent, *deterministic = selection
    b40 = runtime.b40 is not None
    if b40:
        for candidate in deterministic:
            candidate["b40"] = runtime.score_endpoint(candidate["end"], public["deck"], True)
    short_rows, full_rows, proof_seconds = [], [], {}
    short_keys = [sample(root, "short-and-select", i) for i in range(max(DOSES))]
    holdout = [sample(root, "label-holdout", i) for i in range(draws)]
    assert len(set(short_keys+holdout)) == (len(short_keys)+len(holdout))
    for stem, keys in (("short", short_keys), ("select", short_keys[:draws]), ("holdout", holdout)):
        path = base.with_suffix(f".{stem}.json.gz")
        if path.is_file():
            prior = read(path)
            assert prior["menu_sha"] == pin(frozen)["sha256"] and prior["keys"] == keys
            rows = prior["rows"]
            proof_seconds[stem] = prior["proof_s"]
        else:
            routes = [(incumbent, policy) for policy in POLICIES] if stem=="short" else (
                [(c, "P-H") for c in selection])
            buffer = []
            for i, key in enumerate(keys):
                for candidate, policy in routes:
                    item, check = runtime.rollout(root, candidate, key, public, policy, short=stem=="short",
                                                  score_b40=b40 and stem=="short" and policy=="P-H")
                    item["i"] = i
                    if check is None:
                        item["verified"] = False
                    buffer.append((item, check))
            proof_seconds[stem] = runtime.verify(buffer)
            rows = [a for a, _ in buffer]
            save(path, dict(keys=keys, rows=rows, menu_sha=pin(frozen)["sha256"], proof_s=proof_seconds[stem]))
        if stem=="short":
            short_rows=rows
        else:
            full_rows.append(rows)
    short_by_index = {r["i"]:r for r in short_rows if r["policy"]=="P-H"}
    full = [r for r in full_rows[0] if r["candidate"]=="F"]
    parity = [matches(short_by_index[r["i"]], r) for r in full]
    end = {c["id"]:dict(score=c["score"], b40=c.get("b40"), eligible=c["eligible"]) for c in deterministic}
    result = dict(id=root["id"], panel=root["panel"], seed=root["job"]["seed"], room=room(root["job"]),
                  enc=root["job"]["enc"], barrier=root["census"]["reference_barrier"], shape=menu["count"],
                  menu_generation_ns=menu["generation_ns"], retained=end, paired_ph=parity,
                  short_proof=sum(row.get("verified",False) for row in short_rows), short_n=len(short_rows),
                  full_proof=sum(row.get("verified",False) for b in full_rows for row in b),
                  full_n=sum(map(len,full_rows)), proof_seconds=proof_seconds, wall_s=perf_counter()-started,
                  data={k:pin(base.with_suffix(f".{k}.json.gz")) for k in ("menu","short","select","holdout")})
    return result


_RUNTIME=None


def start_worker(enable_b40):
    global _RUNTIME
    _RUNTIME=Runtime(b40=enable_b40)
    Finalize(None,_RUNTIME.close,exitpriority=20)


def work(root, folder, draws):
    file=folder / (root["id"].replace(":","-")+".complete.json.gz")
    if file.is_file():
        return read(file)
    try:
        res=experiment(_RUNTIME,root,folder,draws)
    except Exception:
        res=dict(id=root["id"],panel=root["panel"],seed=root["job"]["seed"],room=room(root["job"]),
                 enc=root["job"]["enc"],error=traceback.format_exc())
        _RUNTIME.reset()
    save(file,res)
    return res


def run(stage, processes, limit, draws, enable_b40, attempt):
    plan = development() if stage=="development" else read(OUT/"independent-plan.json.gz")
    roots = plan["roots"][:limit]
    folder=RAW/"series"/(stage if attempt==1 else f"{stage}-r{attempt}")
    started, consumed=perf_counter(),cpu()
    pending, finished={},[]
    speed=None
    queue=iter(roots)

    def assign(pool):
        margin=max(35, (speed or 0)*1.75)
        if time()+margin>=cutoff("assignment"):
            return
        r=next(queue,None)
        if r is not None:
            pending[pool.submit(work,r,folder,draws)]=r["id"]

    with ProcessPoolExecutor(processes,initializer=start_worker,initargs=(enable_b40,)) as pool:
        for _ in range(processes):
            assign(pool)
        while pending:
            done,_=wait(pending,return_when=FIRST_COMPLETED)
            for f in done:
                root_id=pending.pop(f)
                result=f.result()
                assert root_id==result["id"]
                finished.append(result)
                if "error" not in result:
                    speed=(speed*.8+result["wall_s"]*.2) if speed is not None else result["wall_s"]
                if len(finished)%4==0 or "error" in result:
                    print(stage,len(finished),len(roots),round(perf_counter()-started,1),
                          round(speed or 0,2),sum("error" in x for x in finished),
                          result.get("error","")[-900:],flush=True)
                assign(pool)
    existing=sorted(folder.glob("*.complete.json.gz"))
    counts=Counter(r["room"] for r in finished if "error" not in r)
    save(OUT/f"{folder.name}-run.json",dict(planned=len(roots), completed=len(finished), rooms=counts,
         results=[pin(x) for x in existing], elapsed_s=perf_counter()-started,
         cpu_s=cpu()-consumed, processes=processes, draws=draws, b40=enable_b40,
         failures=[x for x in finished if "error" in x]))


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("stage",choices=("development","independent"))
    cli.add_argument("--processes",type=int,default=8)
    cli.add_argument("--limit",type=int,default=None)
    cli.add_argument("--draws",type=int,choices=(16,32),default=DRAWS)
    cli.add_argument("--b40",action="store_true")
    cli.add_argument("--attempt",type=int,default=1)
    options=cli.parse_args()
    run(options.stage,options.processes,options.limit,options.draws,options.b40,options.attempt)
