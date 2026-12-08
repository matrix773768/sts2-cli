"""Extend the natural census into later acts without enabling any chance intervention."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from itertools import groupby
import os
import shutil
from statistics import fmean
import subprocess
import threading
from time import perf_counter, time
import traceback

from paths2 import BUILD, DOMAINS, HERE, OUT, RAW, REPO, configure, cutoff, open_pin, pin, read, save, sha
from chance_build import change
from chance_design import rank
from chance_panel import census_rows
from chance_runtime import Proof, Runtime, p
from chance_analyze import clustered
from protocol2 import make_keys, ordered_candidates
from search_census import root as make_root
from sources2 import is_c, verify_domains


def build():
    prior = read(OUT/"build-r2.json")
    origin = open_pin(prior["source"]).parents[2]
    destination = BUILD/"source-late"
    binary = "rep18_chance2_late"
    shutil.copytree(origin,destination)
    source = destination/"src/bin/collect.rs"
    text = change(source.read_text("utf8"), 'if won_stage==1 {break "Boss1Clear".into();}',
                  'if won_stage==1 && job["source_late"]!=true {break "Boss1Clear".into();}')
    source.write_bytes(text.encode())
    cargo = destination/"Cargo.toml"
    cargo.write_bytes(change(cargo.read_text("utf8"), 'name="rep18_chance2_r2"',f'name="{binary}"').encode())
    tools = REPO.parent/"infra3a-tools"
    bins = next((tools/"build-rustup/toolchains").glob("*/bin"))
    target = BUILD/"target"
    env = dict(os.environ, PATH=str(bins)+os.pathsep+os.environ["PATH"],
               CARGO_TARGET_DIR=str(target), CARGO_HOME=str(tools/"build-cargo"),
               CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(bins.parent.rglob("*gcc.exe"))))
    subprocess.run([bins/"cargo.exe","--config",tools/"local.toml","build","--offline","--locked","--release",
                    "-j","3","--features","rep3-probe","--bin",binary,"--manifest-path",cargo],check=True,env=env)
    save(OUT/"late-build.json",dict(source=pin(source),parent=prior["source"],
         binary=pin(target/"release"/f"{binary}.exe"),recipe=sha(HERE/"late2.py")))


def prepare(runtime, seed):
    source, _, speed = runtime.run(p.full(seed, infer=True, extended=True, source_late=True,
                                         chance_events=True, detail=True),engine="late")
    fights = []
    for original in source["settled"]:
        step = original["entry_step"]
        act = source["rows"][step]["board"].get("act",1+sum(
            r["boss"] in (1,2) and r["floor"] < original["floor"] and r["win"] for r in source["settled"]))
        if act < 2:
            continue
        fight = census_rows(source,original,seed)
        fight["job"]["act"] = act
        query = dict(fight["job"], search=False, open=True, audit_root=False, paired_audit=fight["actions"])
        proof, = runtime.proof.check([query])
        assert proof["status"] == "verified" and proof["actions"] == [a[2] for a in original["actions"]]
        assert all(proof[k] == original[k] for k in ("hp","win","entry","potions","after"))
        assert proof["cs"] == [[j-step,board] for j,board in original["cs"]], "C coordinate mismatch"
        events = [(s-step,event,binding,source["rows"][s]["board"]["round"])
                  for s,event,binding in source["chance_events"] if step<=s<step+len(fight["actions"])]
        multi = sum(sum(e[1] in ("unknown_draw","mechanism_rng") for e in group)>1
                    for _,group in groupby(events, key=lambda e:e[3]))
        fights.append(dict(**fight, original=original, proof=proof, events=events, multi_turns=multi))
    return dict(seed=seed, status=source["status"], tape=source["tape"], speed=speed,
                settled=len(source["settled"]), fights=fights)


def run(count, lanes, attempt):
    prior = read(OUT/"late-build.json")
    native = open_pin(prior["binary"])
    first,n = DOMAINS["late"]
    assert 0<count<=n
    configure()
    check = verify_domains()
    local = threading.local()
    runtimes = []

    def one(seed):
        path = RAW/f"late-{attempt}"/f"{seed}.json.gz"
        previous = RAW/"late-2"/path.name
        if attempt==3 and previous.exists():
            accepted = read(previous)
            if "error" not in accepted:
                return pin(previous),accepted
        if not path.exists():
            try:
                if not hasattr(local,"runtime"):
                    local.runtime = Runtime()
                    local.runtime.late = native
                    runtimes.append(local.runtime)
                result = prepare(local.runtime,seed)
            except Exception:
                result = dict(seed=seed,error=traceback.format_exc())
                if hasattr(local,"runtime"):
                    reset(local.runtime)
            save(path,result)
        return pin(path),read(path)

    elapsed = perf_counter()
    records, errors = [], []
    candidates = defaultdict(list)
    census = defaultdict(Counter)
    seen = defaultdict(set)
    seeds = iter(range(first,first+count))
    pending = {}

    def send(pool):
        if time()+115 < cutoff("assignment"):
            seed = next(seeds,None)
            if seed is not None:
                pending[pool.submit(one,seed)] = seed

    try:
        with ThreadPoolExecutor(lanes) as pool:
            for _ in range(lanes):
                send(pool)
            while pending:
                done,_ = wait(pending,return_when=FIRST_COMPLETED)
                for f in done:
                    ref,r = f.result()
                    seed = pending.pop(f)
                    assert seed == r["seed"]
                    records.append(ref)
                    if "error" in r:
                        errors.append(dict(seed=seed,error=r["error"],file=ref))
                    for fight in r.get("fights",[]):
                        act = fight["job"]["act"]
                        seen[act].add(seed)
                        c = census[act]
                        c["fights"] += 1
                        c["turns_multiple_actual_reveals"] += fight["multi_turns"]
                        c["queries"] += len(fight["rows"])
                        for q in fight["rows"]:
                            if is_c(q):
                                c["empty"] += 1
                                c["empty_legal_"+str(q["legal"])] += 1
                                event = q["reference_barrier"]
                                family = "nonrandom" if not event else event["event"]+"/"+event["binding"]["kind"]
                                c["empty_"+family] += 1
                                if q["legal"]>1:
                                    candidates[act].append(make_root(fight,q,"late",family))
                    if len(records)%8 == 0 or "error" in r:
                        print("late",len(records),len(errors),{k:len(v) for k,v in seen.items()},
                              r.get("error","")[-1000:],flush=True)
                    send(pool)
    finally:
        for runtime in runtimes:
            runtime.close()
    chosen = {}
    for act, roots in candidates.items():
        chosen[act] = []
        occupied = set()
        for root in sorted(roots,key=lambda r:rank("chance2-late",r["id"])):
            world = root["job"]["seed"]
            if world not in occupied:
                chosen[act].append(root)
                occupied.add(world)
            if len(chosen[act])>=16:
                break
    name = f"late-census-{attempt}" if count>=64 else f"late-smoke-{attempt}-{count}"
    save(OUT/f"{name}.json.gz",dict(domain=check,sources=records,count=count,errors=errors,eligible=chosen,
             census=census,worlds={k:len(v) for k,v in seen.items()},wall_s=perf_counter()-elapsed))


def inspect(runtime, root):
    public, menu, _ = runtime.fixed_menu(root)
    native, _, _ = runtime.run(dict(root["job"],search=True,one_step=True,detail=True,
                                   audit_root=False,audit_root_public=True))
    initial, = native["rows"]
    assert native["audit_root_public"] == public and initial["native"] == menu["actor"]
    assert menu["count"]==0
    actor_rank = [int(row[2]) for row,_ in sorted(zip(initial["physical"],initial["logits"],strict=True),
                                                 key=lambda pair:-pair[1])]
    legal = [i for i in range(len(public["menu"])) if public["masked"] != i]
    first = dict(menu["baseline_binding"]).copy()
    detailed = {m["reveal_action"]:m["binding"] for m in menu["prefixes"] if "event" in m and not m["prefix"]}
    detailed[menu["actor"]] = first
    board = public["board"]
    bindings = []
    for a in actor_rank+[i for i in legal if i not in actor_rank]:
        action = public["menu"][a]
        if a in detailed:
            binding = detailed[a]
        elif action.startswith("PlayCard") and "hand_idx: " in action:
            slot = int(action.split("hand_idx: ",1)[1].split(",",1)[0].split(" ",1)[0])
            binding = dict(action=action,kind="card",card=board["hand"][slot]["kind"])
        else:
            kind = ("end_turn" if action=="EndTurn" else "potion" if action.startswith("DrinkPotion") else "other")
            binding = dict(action=action,kind=kind,card=None)
        bindings.append([a,binding])
    offer = dict(bindings=bindings,actor=menu["actor"],masked=public["masked"],prefixes=menu["prefixes"])
    return public,ordered_candidates(offer)[:4]


def reset(runtime):
    runtime.reset()
    exe = runtime.proof.exe
    old = runtime.proof
    try:
        old.close()
    except OSError:
        pass
    finally:
        runtime.workers.remove(old)
        runtime.proof = Proof(exe,False)
        runtime.workers.append(runtime.proof)


def probe():
    manifest = OUT/"late-census-3.json.gz"
    if not manifest.exists():
        print("later-act probe deferred until corrected act census is sealed",flush=True)
        return
    sources=read(manifest)
    configure()
    runtime=Runtime()
    proofs, gain, errors = [], defaultdict(list), []
    tick=perf_counter()
    try:
        for act, panel in sources["eligible"].items():
            for root in panel:
                if time()+145 >= cutoff("assignment"):
                    break
                try:
                    public, candidates = inspect(runtime,root)
                    keys = {name:make_keys(root,"late-"+name,n) for name,n in (
                        ("short",4),("selection",8),("holdout",8))}
                    plan = dict(root=root,public=public,candidates=candidates,keys=keys)
                    d = RAW/"late-probe"/root["id"].replace(":","-")
                    menu = d.with_suffix(".menu.json.gz")
                    save(menu,plan)
                    bounds = {}
                    for name,kk in keys.items():
                        short = name=="short"
                        b = []
                        for j,key in enumerate(kk):
                            for candidate in candidates:
                                row,verify_ = runtime.rollout(root,candidate,key,public,
                                                              "P-A" if short else "P-H",short=short,witness=j==0)
                                row["i"] = j
                                if verify_ is None:
                                    row["verified"] = False
                                b.append((row,verify_))
                        cost = runtime.verify(b)
                        bounds[name] = dict(rows=[r for r,p in b],proof_s=cost)
                    result = dict(act=act, id=root["id"], menu=pin(menu), batches=bounds)
                    if all(x["verified"] for b in bounds.values() for x in b["rows"]):
                        val = {name:{c["id"]:fmean(r["quote" if name=="short" else "hp"] for r in v["rows"]
                                                    if r["candidate"]==c["id"]) for c in candidates}
                               for name,v in bounds.items()}
                        best = max(val["selection"],key=val["selection"].__getitem__)
                        q = max(val["short"],key=val["short"].__getitem__)
                        q = q if val["short"][q]-val["short"]["F"]>1 else "F"
                        hold = val["holdout"]
                        result["choices"] = dict(reference=best, short=q, reference_gain=hold[best]-hold["F"],
                                                 short_gain=hold[q]-hold["F"], means=val)
                        gain[act].append((root["job"]["seed"],result["choices"]))
                    path=d.with_suffix(".json.gz")
                    save(path,result)
                    proofs.append(dict(file=pin(path),act=act,choices=result.get("choices"),
                         labeled={n:[sum(r["verified"] for r in b["rows"]),len(b["rows"])] for n,b in bounds.items()}))
                    print("late quote",act,len(proofs),root["id"],bool(result.get("choices")),flush=True)
                except Exception:
                    errors.append(dict(act=act,root=root["id"],error=traceback.format_exc()))
                    print(errors[-1]["error"][-1100:],flush=True)
                    reset(runtime)
    finally:
        runtime.close()
    save(OUT/"late-probe.json",dict(files=proofs,errors=errors,
         summary={act:{m:clustered([(s,r[m]) for s,r in obs]) for m in ("reference_gain","short_gain")}
                  for act,obs in gain.items()},wall_s=perf_counter()-tick))


if __name__ == "__main__":
    cli = ArgumentParser()
    cli.add_argument("program",choices=("build","census","probe"))
    cli.add_argument("--count",type=int,default=64)
    cli.add_argument("--lanes",type=int,default=3)
    cli.add_argument("--attempt",type=int,default=3)
    args = cli.parse_args()
    if args.program=="build":
        build()
    elif args.program=="census":
        run(args.count,args.lanes,args.attempt)
    else:
        probe()
