"""Bounded controls for natural-prefix task C and official Boss-boundary tracker reset."""
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from contextlib import ExitStack
from functools import partial
import gzip
import json
import os
from time import perf_counter, time_ns
import sys

from ceiling01_capture import dependencies
from ceiling02_pair import JsonPipe, Official, payload_hash, run_tape, summarize
from ceiling02_paths import OUT, RAW, artifact, checked, pin, read, save
from ceiling02_produce import initialize
from ceiling1_panel import BOSSES, policy
from ceiling2_pair import collect_boss, natural_jb_entry
from ceiling2_source import scorer


def task_c(which):
    choices = {}
    for row in read(OUT/f"jb-{which}.json")["results"]:
        if row["end"]["status"] == "boss_entrance":
            choices.setdefault(row["end"]["encounter"], row)
    assert set(choices)==set(BOSSES)
    folder = RAW/"controls"/("c-"+str(time_ns()))
    folder.mkdir(parents=True)
    begin = perf_counter()
    native = checked(artifact("build-auditor-plating.json")["binary"])[0]
    roots = []
    for index,row in enumerate(choices.values()):
        entry = natural_jb_entry(row,index)
        with JsonPipe([native],folder/f"{entry['seed']}.log",os.environ.copy()) as rust:
            root = rust.ask({"seed":entry["seed"]})
            for native_action in entry["original_tape"]:
                root = rust.ask({"action":native_action})
                assert "error" not in root
        roots.append({"entry":entry,"root":root})
    proofs = []
    with ProcessPoolExecutor(4,initializer=initialize,initargs=(policy(),)) as pool:
        for old,result in zip(roots,pool.map(collect_boss,roots),strict=True):
            original = old["entry"]
            current = result.get("entry",{})
            same = all(current.get(k)==original[k] for k in ("jb_tape","original_result"))
            frozen = original["branch"]
            if frozen and result["status"]=="jb_boss_search_settled":
                first = next((q for q in result["episode"]["search_log"] if "chosen" in q and len(q["options"])>=2),None)
                if first:
                    picked = first["chosen"]
                    alt = next(j for j in range(len(first["options"])) if j!=picked)
                    candidate = [first["options"][j] for j in (picked,alt)]
                    same_candidate = (frozen["transition_count"]==first["stats"]["steps"]
                                      and frozen["actions"]==[o["actions"] for o in candidate]
                                      and frozen["ends"]==[o["end"] for o in candidate])
                else:
                    same_candidate = False
            else:
                same_candidate = None
            path = folder/f"{original['seed']}.private.json.gz"
            save(path,result)
            proofs.append({"seed":original["seed"],"encounter":original["encounter"],"settlement_and_actions_equal":same,
                           "first_candidate_set_equal":same_candidate,"evidence":pin(path)})
    save(OUT/"control-task-c.json",{"wall_s":perf_counter()-begin,"results":proofs})


def boss_tracker():
    dependencies()
    formal = read(OUT/"scale.json")["sources"]
    choices = {}
    for seed in formal:
        path = RAW/"sn-sources"/"formal"/str(seed)/"result.json"
        if path.exists():
            row = read(path)
            if row["cold_verified"] and row["end"]["status"]=="boss_entrance":
                choices.setdefault(row["end"]["encounter"], row)
    assert set(choices)==set(BOSSES)
    folder = RAW/"controls"/("sn-"+str(time_ns()))
    folder.mkdir(parents=True)
    t = perf_counter()

    def compare(row):
        where = folder/str(row["seed"])
        where.mkdir()
        source = read(checked(row["tape"])[0])
        public, = [r for r in row["assets"] if r["path"].endswith("/sn/observations.public.jsonl.gz")]
        with gzip.open(checked(public)[0],"rt",encoding="utf8") as stream:
            recent = [json.loads(line) for line in stream][-3:]
        cold_dir = where/"c"
        warm_dir = where/"w"
        cold_dir.mkdir()
        warm_dir.mkdir()
        with ExitStack() as ctx:
            host = ctx.enter_context(Official(row["seed"],where))
            cold = ctx.enter_context(scorer(cold_dir))
            warm = ctx.enter_context(scorer(warm_dir))
            frame = host.reset()
            for step in source["steps"]:
                state = host.state(frame)
                assert payload_hash(frame)==step["public"]
                frame = host.step(state["proof"]["actions"][step["row"]])
            assert payload_hash(frame)==source["end"]["public"] and frame.hdraw is None
            for obs in recent:
                warm.ask({k:obs[k] for k in ("frame","previous","decision")})
            query = {"frame":bytes(frame.payload).hex(),"decision":len(source["steps"])}
            score_cold = cold.ask(dict(query,previous=-1))
            score_warm = warm.ask(dict(query,previous=source["steps"][-1]["row"]))
            score = lambda data:{k:v for k,v in data.items() if k!="cpu_wall_s"}
            result = {"same_scores":score(score_cold)==score(score_warm),"public_sha256":payload_hash(frame),
                      "cold":score_cold,"warm":score_warm}
        receipts = {"seed":row["seed"],"encounter":row["end"]["encounter"],**result,
                    "assets":[pin(p) for p in where.glob("**/*") if p.is_file()]}
        return receipts

    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(compare,choices.values()))
    save(OUT/"control-boss-tracker.json",{"wall_s":perf_counter()-t,"results":results})


def preflight_jb(which="all"):
    dependencies()
    slots = {}
    rows = []
    chosen = read(OUT/"jb-formal.json")["results"]
    for index,row in enumerate(chosen):
        if row["end"]["status"]=="boss_entrance":
            boss = row["end"]["encounter"]
            count = slots.get(boss,0)
            if count < 16:
                rows.append(natural_jb_entry(row,index))
                slots[boss] = count+1
    if which=="failed":
        completed = {}
        for past in sorted(OUT.glob("preflight-jb-*.json")):
            completed.update((r["seed"],r["attempt"]["status"]) for r in read(past)["results"])
        rows = [r for r in rows if completed.get(r["seed"]) not in {"native_win","native_death"}]
    folder = RAW/"pre-jb"/str(time_ns())
    folder.mkdir(parents=True)
    start = perf_counter()

    def one(entry):
        path = folder/str(entry["seed"])
        record = run_tape(entry,path,"jb")
        out = {"id":entry["id"],"seed":entry["seed"],"encounter":entry["encounter"],"attempt":summarize(record),
               "assets":[pin(p) for p in path.iterdir() if p.is_file()]}
        save(path/"result.json",out)
        print("jb verification only",entry["seed"],record["status"],flush=True)
        return out

    with ThreadPoolExecutor(5) as pool:
        result = list(pool.map(one,rows))
    save(OUT/f"preflight-jb-{folder.name}.json",{"wall_s":perf_counter()-start,"results":result})


def outside_jb_ledger():
    dependencies()
    assigned = read(OUT/"panel.json")["formal"]
    inside = {row["seed"] for row in assigned if row["origin"]=="JB"}
    source = read(OUT/"jb-formal.json")["results"]
    folder = RAW/"jb-reserve-proof"/str(time_ns())
    folder.mkdir(parents=True)
    start = perf_counter()

    def verify(row):
        work = folder/str(row["seed"])
        if row["end"]["status"] == "boss_entrance":
            entry = natural_jb_entry(row,source.index(row))
            result = run_tape(entry,work,"jb")
        else:
            native = read(checked(row["tape"])[0])
            if row["end"]["status"]!="death" or not native.get("world"):
                return {"seed":row["seed"],"status":"source_unresolved"}
            light = {"seed":row["seed"],"original_tape":native["world"]["tape"],"jb_tape":[]}
            result = run_tape(light,work,"source-death")
        return {"seed":row["seed"],"status":result["status"],"result":summarize(result),
                "assets":[pin(p) for p in work.iterdir() if p.is_file()]}
    with ThreadPoolExecutor(5) as pool:
        rows = list(pool.map(verify,[q for q in source if q["seed"] not in inside]))
    save(OUT/"jb-reserve-native-proofs.json",{"results":rows,"wall_s":perf_counter()-start})


if __name__=="__main__":
    command,*args = sys.argv[1:]
    {"task-c":task_c,"tracker":boss_tracker,"jb-preflight":preflight_jb,"jb-reserve":outside_jb_ledger}[command](*args)
