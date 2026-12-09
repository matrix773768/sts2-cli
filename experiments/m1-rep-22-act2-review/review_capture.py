"""Freeze the human-review roster and verify additional detail against historical FULL tapes."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from multiprocessing.util import Finalize
from pathlib import Path
import subprocess
from time import perf_counter
import traceback

from review_job import ARM, BASE, HISTORY, POLICY, ROOT, open_pin, output, pin, read, save, sha
from review_index import read_gzip

BOSS = {"KAISER_CRAB_BOSS": ("Crusher","Rocket"), "KNOWLEDGE_DEMON_BOSS": ("KnowledgeDemon",),
        "THE_INSATIABLE_BOSS": ("TheInsatiable",)}
SALT = "REP-22-ACT2-REVIEW/legacy-full/v1"
LAB = None


def observe(exe, requests, destination):
    path = destination.with_suffix(".input.json")
    save(path,requests)
    subprocess.run([exe,path,destination],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    return read(destination)


def validate_native(source, observed):
    assert observed["seed"] == source["seed"] and observed["hash"] == source["hash"]
    assert observed["steps"] == len(source["tape"]) and observed["settlements"] == source["settlements"]
    assert observed["death"] == (source["status"]=="Death")
    final = [source[k] for k in ("entry_step","floor","encounter","room","boss","entry_hp")]
    assert observed["entries"][-1]==final


def death_progress(encounter, entry, terminal):
    required = Counter(BOSS[encounter])
    start = {name: cap for name,hp,cap in entry if name in required}
    last = {name: now for name,now,cap in terminal if name in required}
    if Counter(name for name,_,_ in entry if name in required) != required:
        return None
    if Counter(name for name,_,_ in terminal if name in required) != required:
        return None
    if any(cap != start[name] or not 0 <= now <= cap for name,now,cap in terminal if name in required):
        return None
    if any(name not in required and name != "Wuppy" for name,_,_ in terminal):
        return None
    return 1-max(1,sum(last.values()))/sum(start.values())


def rank(category, seed):
    return sha256(f"{SALT}|{category}|{seed}".encode()).hexdigest()


def prescribed(rows, depth):
    used = set()
    result = []

    def choose(label, candidates, extra=None):
        candidates = [row for row in candidates if row["seed"] not in used]
        row = min(candidates,key=lambda r: rank(label,r["seed"]))
        used.add(row["seed"])
        public = {k:v for k,v in row.items() if k not in ("tape","settlements")}
        result.append(dict(case=f"case-{len(result)+1:02}", stratum=label, **public,
                           eligible_count=len(candidates), selection_key=rank(label,row["seed"]), **(extra or {})))

    for enc in BOSS:
        matches = [x for x in rows if x["act"]==2 and x["encounter"]==enc and x["room"]=="Boss"]
        choose(enc+"/win",[r for r in matches if r["win"]])
        lost = [(depth[r["seed"]]["progress"],r) for r in matches if not r["win"] and depth[r["seed"]]["progress"] is not None]
        lost.sort(key=lambda pair:(pair[0],pair[1]["seed"]))
        k = (len(lost)+3)//4
        assert k>=1 and len(lost)>=2*k
        for tag, pool in (("high",lost[-k:]),("low",lost[:k])):
            choose(enc+"/"+tag,[v for _,v in pool],dict(z_bounds=[pool[0][0],pool[-1][0]],
                                                     qualified_deaths=len(lost),all_deaths=sum(not x["win"] for x in matches)))
    choose("act2/elite-death",[r for r in rows if r["act"]==2 and r["room"]=="Elite" and not r["win"]])
    choose("act2/normal-death",[r for r in rows if r["act"]==2 and r["room"]=="Normal" and not r["win"]])
    choose("act1/death",[r for r in rows if r["act"]==1 and not r["win"]])
    assert len(result)==len(used)==12
    for item in result:
        if item["seed"] in depth:
            item["terminal_progress"] = depth[item["seed"]]["progress"]
    return result


def select(index, exe):
    rows = [r for r in read(open_pin(index["index"])) if r["eligible"]]
    losses = [r for r in rows if r["act"]==2 and r["room"]=="Boss" and not r["win"]]
    requests = [dict(seed=r["seed"],tape=r["tape"],capture=r["entry_step"],death_roster=True) for r in losses]
    path = output()/"boss-terminal.json"
    audit = observe(exe, requests, path)
    depth = {}
    for source, observed in zip(losses,audit,strict=True):
        validate_native(source,observed)
        opening, ending = observed["opening_roster"], observed["death_roster"]
        z = death_progress(source["encounter"],opening,ending)
        depth[source["seed"]] = dict(progress=z,opening=opening,ending=ending)
    cases = prescribed(rows,depth)
    plan = dict(base=BASE, policy=sha(POLICY), algorithm="low/high inclusive rank quartiles, ordered by (Z, seed); min SHA-256 within stratum",
                salt=SALT, identity="ACT2-0 confirm-v1, Legacy-A2, Official/off/W, FULL, B2-NBC U5313/O96",
                count=len(rows), boss_deaths=len(losses), missing_progress=sum(x["progress"] is None for x in depth.values()),
                terminal=pin(path), cases=cases, death_progress={str(k):v for k,v in depth.items()})
    save(output()/"selection.json",plan)
    print("Frozen review roster:",[(r["case"],r["seed"],r["stratum"]) for r in cases],flush=True)
    return cases,{x["seed"]:x for x in rows}


def setup(binary, proof):
    global LAB
    from act2_play import Lab
    LAB = Lab(output(),Path(binary),Path(proof))
    Finalize(None,LAB.close,exitpriority=25)


def rank_candidates(query):
    if not query.get("scores"):
        return []
    scores, options = query["scores"],query["options"]
    ranking = sorted(range(len(scores)),key=lambda i:(-scores[i],i))
    selected = ranking[:3]
    chosen = query.get("chance_override",query.get("chosen"))
    if chosen is not None and chosen not in selected:
        selected.append(chosen)
    first = options[ranking[0]]["actions"][0]
    alternative = next((i for i in ranking if i not in selected and options[i]["actions"][0]!=first),None)
    if alternative is not None:
        selected.append(alternative)
    return selected


def bind_candidates(source, world, fight):
    from native22 import fight_job
    requests, metadata = [], []
    for q in world["search_log"]:
        step = q["step"]
        if not source["entry_step"]<=step<=source["end_step"]:
            continue
        for i in rank_candidates(q):
            option = q["options"][i]
            job = fight_job(source["seed"],world["tape"][:step],fight) | {"act":source["act"]}
            requests.append(dict(job,search=False,open=True,paired_audit=option["actions"],chance_first_c=True))
            metadata.append((step,i,option))
    result = []
    for start in range(0,len(requests),24):
        chunk = requests[start:start+24]
        proofs = LAB.proof.check(chunk)
        for (step,i,option), proof in zip(metadata[start:start+24],proofs,strict=True):
            end = option["end"]
            if end.get("terminal"):
                matched = (proof["status"]=="verified" and proof["hp"]==end["hp"] and not proof["cs"])
            else:
                matched = proof["status"]=="verified_first_c" and proof["board"]==end and proof["step"]==len(option["actions"])-1
            result.append(dict(step=step,candidate=i,matched=matched,proof=proof if matched else {"status":proof["status"]}))
    return result


def policy_detail(source, original, observed):
    from act2_play import ARMS, without_times
    from native22 import p
    from official20 import ARM as BATTLE

    seed = source["seed"]
    label, scope, readout = ARMS[ARM]
    LAB.bridge.controller = LAB.controller(label,scope,readout)
    native = p.native.learning.probability
    scores = []

    def intercept(*args,**kwargs):
        result = native(*args,**kwargs)
        scores.append(result.tolist())
        return result

    p.native.learning.probability = intercept
    try:
        job=p.full(seed,infer=True,extended=True,record=True,ov_record=True,ov_epsilon=0,ov_control=False,
                   act2_run=True,act2_chance=True,detail=True)
        world, data=LAB.run(job,BATTLE)
    finally:
        p.native.learning.probability = native
    archived = original["world"]
    for key in ("status","steps","tape","hash","settled","act2_milestones","ov_fights","ov_end","all_card_picks"):
        assert world[key]==archived[key], f"detail parity {key}"
    assert without_times(world["search_log"])==without_times(archived["search_log"]), "complete O96 menus/scores"
    for kind in ("b_receipts","c_receipts"):
        def clean(rows):
            return [q | {"samples":[{k:v for k,v in r.items() if k not in ("proof","verified")} for r in q["samples"]]} for q in rows]
        assert without_times(clean(data[kind]))==without_times(clean(original["result"][kind])), kind
    # detail view rows are interleaved with recorded outside rows. Only use the native tensor rows.
    details = [r for r in world["rows"] if "physical" in r]
    assert len(details)==len(world["tape"]) and [r["native"] for r in details]==world["tape"]
    actor, outside = [], []
    original_queries = {q["step"]:q for q in archived["search_log"]}
    def scores_for(i, detail):
        best = max(range(len(detail["logits"])),key=detail["logits"].__getitem__)
        ids = [int(f[2]) for f in detail["physical"]]
        return dict(step=i,actions=ids,logits=detail["logits"],probabilities=detail["prob"],actor_native=ids[best])

    for row in observed["actions"]:
        i = row["step"]
        detail=details[i]
        assert detail["board"]==row["before"]["board"]
        assert all(row["before"]["menu"][f[2]]==a for f,a in zip(detail["physical"],detail["menu"],strict=True))
        rating = scores_for(i,detail)
        if i in original_queries:
            assert rating["actor_native"] == original_queries[i]["actor"]
        actor.append(rating)
    for row in archived["rows"]:
        i=row["step"]
        detail=details[i]
        assert detail["board"] is None
        assert all(row["menu"][f[2]]==a for f,a in zip(detail["physical"],detail["menu"],strict=True))
        rating=scores_for(i,detail)
        assert rating["actor_native"]==row["base"]
        outside.append(rating)
    bx = []
    for (step,_base,chosen,_skip), probabilities in zip(archived["picks"],scores,strict=True):
        row = next(r for r in archived["rows"] if r["step"] == step)
        ids = [i for i,a in enumerate(row["menu"]) if a.startswith("PickCardReward")]
        assert len(ids)==len(probabilities) and ids[max(range(len(ids)),key=probabilities.__getitem__)]==chosen
        bx.append(dict(step=step,ids=ids,probabilities=probabilities))
    return actor,bx,outside


def capture(item):
    case, source, observed = item
    start=perf_counter()
    raw = read_gzip(source["source"])
    original = next(w["arms"][ARM] for w in raw if w["seed"]==source["seed"])
    world = original["world"]
    assert original["verified"] and original["verification"]=="FULL" and world["tape"]==source["tape"]
    validate_native(source,observed)
    fight = world["settled"][-1]
    frames = observed["actions"]
    assert [[s["step"],s["native"],s["action"]] for s in frames]==fight["actions"]
    actual_entry = next(f["entry"] for f in world["ov_fights"] if f["step"]==source["entry_step"])
    assert frames[0]["before"]["run"] == actual_entry
    assert observed["end"]["run"]==world["ov_end"]
    receipt = dict(tape_exact=True, actions_exact=True, entry_exact=True, settlement_exact=True, review_detail=False)
    actor,bx,outside,binding = [],[],[],[]
    try:
        actor,bx,outside = policy_detail(source,original,observed)
        receipt["review_detail"] = True
    except Exception:
        receipt["detail_error"] = traceback.format_exc()
        print(case["case"],receipt["detail_error"][ -3000:],flush=True)
    try:
        binding = bind_candidates(source,world,fight)
    except Exception:
        receipt["candidate_error"] = traceback.format_exc()
        print(case["case"],receipt["candidate_error"][ -3000:],flush=True)
    info = dict(case=case, proof=original["proof"], variant=original["variant"],
        run={k:world[k] for k in ("boss","cards","maps","ov_fights","ov_end","act2_milestones","rows","settled","tape","hash")},
        observed=observed, actor=actor,bxl=bx, outside_scores=outside, candidate_paths=binding,
        search=world["search_log"], b_quotes=original["result"]["b_receipts"], c_quotes=original["result"]["c_receipts"], receipt=receipt)
    dest=output()/"cases"/(case["case"]+".json.gz")
    save(dest,info)
    return dict(case=case["case"], raw=pin(dest), receipt=receipt, seconds=perf_counter()-start, actor=len(actor),
                rewards=len(bx), outside=len(outside), candidate_paths=len(binding), candidate_verified=sum(r["matched"] for r in binding))


def main():
    arg=ArgumentParser(description=__doc__)
    arg.add_argument("--index",default="legacy-index-v1")
    arg.add_argument("--observer",default="observer-v1")
    arg.add_argument("--workers",type=int,default=4)
    arg.add_argument("--prior")
    cli=arg.parse_args()
    start=perf_counter()
    index=read(ROOT/cli.index/"result.json")
    observer=read(ROOT/cli.observer/"artifact.json")
    exe=open_pin(observer["binary"])
    native=read(HISTORY/"native-v3/artifact.json")
    choices,rows=select(index,exe)
    if cli.prior:
        assert read(ROOT/cli.prior/"selection.json")["cases"]==choices
    requests=[dict(seed=c["seed"],tape=rows[c["seed"]]["tape"],capture=c["entry_step"]) for c in choices]
    trace=output()/"selected-tapes.json"
    observations=observe(exe,requests,trace)
    (output()/"cases").mkdir()
    work=list(zip(choices,[rows[c["seed"]] for c in choices],observations,strict=True))
    args=(open_pin(native["binary"]), open_pin(native["act2_proof"]["binary"]))
    report=[]
    with ProcessPoolExecutor(max_workers=cli.workers,initializer=setup,initargs=args) as pool:
        for result in pool.map(capture,work):
            print(result["case"],"detail",result["receipt"]["review_detail"],"paths",result["candidate_verified"],flush=True)
            report.append(result)
            save(output()/"progress.json",report)
    save(output()/"result.json",dict(selection=pin(output()/"selection.json"), observer=observer["binary"],
         native=native["binary"], independent=native["act2_proof"]["binary"], timings=perf_counter()-start, cases=report))


if __name__=="__main__":
    main()
