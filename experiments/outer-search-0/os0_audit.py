"""Reopen every atomic publication. No simulation or partial sample imputation."""
from os0_run import *
from tp8_validate import validate_policy
from bench import digest
from bv_hive import boss_progress
from concurrent.futures import ProcessPoolExecutor
import msvcrt


def verify_chunk(args):
    home,rows,roots=args
    assert not (ROOT/"stop.json").exists()
    return [audit(case,item,home,roots) for case,item in rows]


def audit(case,item,home,roots):
    r=roots[case["origin"]]
    f,k,i=case["fold"],case["k"],case["option"]
    seed,q=query(r,i,f,k)
    assert seed==case["menu"]["seed"] and q==case["study_query"]
    ref=item["file"]
    path=home/f'p00-{item["id"]:05}.json.gz'
    assert ref["path"]==path.relative_to(ASSET).as_posix()
    raw=path.read_bytes()
    assert len(raw)==ref["bytes"] and sha256(raw).hexdigest()==ref["sha256"]
    body=orjson.loads(gzip.decompress(raw))
    proof=body["proof"]
    assert proof["query"]==q and proof["seed"]==seed and proof["arm"]=="B2-NBC"
    assert proof["verified"] and not proof["invalid"] and not proof["conditional_C"]
    assert digest(proof)==body["digest"]==item["digest"]
    actual=proof["actual_proof"]
    a=proof["entry"]
    assert a==actual["outer_root"] and actual["outer_after"]==proof["after"]
    assert actual["status"]=="verified" and a["encounter"]==r["boss"] and a["room"]=="Boss"
    assert a["move"]==q["os0_move"] and "os0_witness" not in q
    equal(a["pre_move"],r["choices"][i]["state"])
    assert a["source"]==a["entered"]==dict(a["pre_move"],floor=31)
    assert a["entry_hp"]==a["entered"]["hp"]==r["choices"][i]["state"]["hp"]
    fight=proof["fight"]
    assert actual["actions"]==[row[2] for row in fight["actions"]]
    assert proof["actions"]==[row[1] for row in fight["actions"]]
    assert all(actual[key]==fight[key] for key in ("hp","win","entry","potions","after","cs"))
    assert fight["win"]==proof["win"] and fight["hp"]==proof["hp"]
    assert proof["status"]==("BattleVictory" if proof["win"] else "Death")
    assert 1+proof["short_verified"]==1+item["short"]==sum(m["host"]["jobs"] for m in body["meters"])
    assert item["end"]>=item["verified"]>=item["collected"]>=item["start"]
    metrics=validate_policy(case,body,"o96")
    assert metrics["b_verified"]==proof["short_verified"]
    board=a["initial"]["board"]
    first=[[e["kind"].removeprefix('MonsterId("').removesuffix('")'),e["hp"],e["max_hp"]] for e in board["enemies"]]
    progress=boss_progress(r["boss"],first,actual.get("ov_enemies",[]),proof["status"])
    potions=fight["potions"]
    # Per-case work weights are rescaled to whole-job CPU for comparisons.
    cpu=sum(item[key+"_cpu_cycles"][0] for key in ("collector","verifier","host"))
    return dict(seed=r["seed"],fold=f,k=k,option=i,world=q["key"],actor=seed,win=int(proof["win"]),
        pre_hp=a["entry_hp"],board_hp=board["hp"],entry=fight["entry"],
        hp=proof["hp"] if proof["win"] else 0,progress=progress,
        potions=potions if isinstance(potions,int) else len(potions),cpu_ns=cpu,bytes=len(raw),
        actions=len(proof["actions"]),o96=metrics["roots"],transitions=metrics["transitions"],
        b=metrics["b_verified"],b_rejected=metrics["b_samples"]-metrics["b_verified"],
        b_transitions=metrics["b_transitions"],fingerprint=ref["sha256"])


def review(name):
    safe()
    home=ROOT/"battles"/name
    job,=(home/"jobs").glob("*.json")
    stats=read(job)
    assert not stats["forced"] and stats["exit"]==stats["active_after"]==0
    result=read(home/"result.json")
    plan_ref=read(ROOT/"dispatch"/(name+".json"))["plan"]
    assert result["panel"]==plan_ref
    assert result["pool_binary"]==pin(binary("q")) and result["configuration"]["candidate"]==pin(binary("s"))
    cases=read(open_pin(plan_ref))["cases"]
    role=name.rstrip("0123456789")
    raw=read(ROOT/(role+".json.gz"))
    roots={r["seed"]:r for r in (raw if role=="pilot" else raw["roots"])}
    seen=set()
    entries=[]
    for file in sorted(home.glob("lane-*.jsonl")):
        with file.open("rb") as stream:
            for line in stream:
                assert line.endswith(b"\n")
                item=orjson.loads(line)
                idx=item["id"]
                assert idx not in seen and cases[idx]["id"]==idx
                seen.add(idx)
                entries.append((cases[idx],item))
    assert len(seen)==result["expected"]==result["completed"]==len(cases)
    assert len(list(home.glob("p00-*.json.gz")))==len(seen)
    def chunks():
        for idx in range(0,len(entries),32):
            block=entries[idx:idx+32]
            yield home,block,{case["origin"]:roots[case["origin"]] for case,_ in block}
    rows=[]
    with ProcessPoolExecutor(max_workers=5) as pool:
        for block in pool.map(verify_chunk,chunks()):
            rows.extend(block)
            if len(rows)%512==0:
                print(name,"rechecked",len(rows),datetime.now(TZ).isoformat(),flush=True)
    phase,=result["phases"]
    assert phase["completed"]==len(rows)
    costs=dict(cases=len(rows),cpu=stats["cpu"],wall=stats["stop"]-stats["start"],
        warm_cpu=phase["cpu_s"],warm=phase["wall_ns"]/1e9,peak_mb=stats["peak_mb"],active=stats["active_after"])
    records=sorted(rows,key=lambda x:(x["seed"],x["fold"],x["k"],x["option"]))
    totals={k:sum(x[k] for x in records) for k in ("bytes","b","b_rejected","b_transitions","actions","o96","transitions")}
    print(name,costs,totals,flush=True)
    fixed(ROOT/"audits"/(name+".json.gz"),dict(plan=plan_ref,job=pin(job),result=pin(home/"result.json"),
            rows=records,costs=costs,totals=totals))


if __name__=="__main__":
    for name in sys.argv[1:]:
        path=ROOT/"audits"/(name+".json.gz")
        with (ROOT/(name+".audit.lock")).open("a+b") as handle:
            if not handle.tell():
                handle.write(b"1")
                handle.flush()
            handle.seek(0)
            while True:
                try:
                    msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
                    break
                except OSError:
                    time.sleep(10)
            if not path.exists():
                review(name)
