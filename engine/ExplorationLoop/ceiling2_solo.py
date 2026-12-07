"""Complete the official SN Boss route when the reverse Rust bridge cannot certify an arm."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from datetime import datetime
import gzip
import json
from time import perf_counter, time_ns

from ceiling01_capture import dependencies
from ceiling02_binding import Difference
from ceiling02_pair import Official, payload_hash
from ceiling02_paths import CLOCK, OUT, RAW, checked, digest, pin, read, save
from ceiling2_source import official_terminal, scorer


def execute(source, directory, frozen=None):
    from spire.schema import G

    directory.mkdir(parents=True)
    steps = []
    start = perf_counter()
    result = {"status": "sn_solo_unresolved"}
    try:
        with ExitStack() as ctx:
            host = ctx.enter_context(Official(source["seed"], directory))
            policy = ctx.enter_context(scorer(directory)) if frozen is None else None
            inbox = ctx.enter_context(gzip.open(directory/"observations.public.jsonl.gz","wt",encoding="utf8",compresslevel=1))
            frame = host.reset()
            for i, step in enumerate(source["steps"]):
                prior = host.state(frame)
                if payload_hash(frame) != step["public"] or digest(prior) != step["native"]:
                    raise Difference("sn_solo_source_replay_delta", step=i)
                frame = host.step(prior["proof"]["actions"][step["row"]])
            begin = host.state(frame)
            if (digest(begin) != source["end"]["native"] or payload_hash(frame) != source["end"]["public"]
                    or not bool(frame.gvals[G.IN_COMBAT])):
                raise Difference("sn_solo_root_replay_delta")
            entry_hp = begin["player"]["hp"]
            potions = 0
            previous = source["steps"][-1]["row"] if source["steps"] else -1
            while len(steps) < 650:
                if frame.is_terminal:
                    end = official_terminal(frame)
                    if end["status"] != "death":
                        raise Difference("sn_solo_nondeath_terminal", reason=end["reason"])
                    result = {"status":"native_death", "win":False, "hp":0}
                    break
                original = host.state(frame)
                if not bool(frame.gvals[G.IN_COMBAT]):
                    if original["room"] != source["end"]["encounter"] or original["decision"] != "Reward":
                        raise Difference("sn_solo_unrecognized_boss_exit", decision=original["decision"], room=original["room"])
                    result = {"status":"native_win", "win":True, "hp":original["player"]["hp"]}
                    break
                if frozen is None:
                    scores = policy.ask({"frame":bytes(frame.payload).hex(),"previous":previous,
                                         "decision":len(source["steps"])+len(steps)})
                    if "error" in scores:
                        raise Difference("sn_solo_policy_refused", detail=scores)
                    row = scores["row"]
                else:
                    expected = frozen["moves"][len(steps)]
                    if payload_hash(frame) != expected["public"] or digest(original) != expected["native"]:
                        raise Difference("sn_solo_cold_boss_delta", step=len(steps))
                    row = expected["row"]
                    scores = None
                move = original["proof"]["actions"][row]
                potions += int(move["verb"]=="UsePotion")
                inbox.write(json.dumps({"frame":bytes(frame.payload).hex(),"previous":previous,
                                        "decision":len(source["steps"])+len(steps),"row":row},separators=(",",":"))+"\n")
                steps.append({"public":payload_hash(frame),"native":digest(original),"row":row,
                              "action":move,"scores":scores,"turn":original["proof"]["turn"]})
                frame = host.step(move)
                previous = row
            if result["status"] in {"native_win","native_death"}:
                result.update(potions=potions, entry_hp=entry_hp, actions=len(steps),
                              rounds=max((m["turn"] or 0 for m in steps),default=0), public=payload_hash(frame))
    except Difference as exc:
        result = {"status":exc.category,"reason":exc.evidence}
    except Exception as exc:
        result = {"status":"sn_solo_interface_error","error":type(exc).__name__,"detail":str(exc)[:800]}
    receipt = {"outcome":result,"moves":steps,"wall_s":perf_counter()-start}
    save(directory/"receipt.private.json.gz",receipt)
    return receipt


def verified_solo(origin, directory):
    if not origin["cold_verified"]:
        return {"verified":False,"reason":"source not independently restored"}
    source = read(checked(origin["tape"])[0])
    route = execute(source, directory/"sn")
    cold = execute(source, directory/"cold", frozen=route) if route["outcome"]["status"] in {"native_win","native_death"} else None
    return {"verified":cold is not None and route["outcome"]==cold["outcome"] and len(route["moves"])==len(cold["moves"]),
            "outcome":route["outcome"], "cold":cold and cold["outcome"],
            "wall_s":route["wall_s"]+(cold["wall_s"] if cold else 0),
            "assets":[pin(p) for p in directory.glob("*/*") if p.is_file()]}


def close_sources():
    from ceiling2_stats import main_pairs
    dependencies()
    study = read(OUT/"panel.json")
    known = {row["seed"]:row["sn"] for row in main_pairs(study) if row["origin"]=="SN" and row["sn"] is not None}
    book = read(OUT/"sn-formal.json")["results"]
    missing = [row for row in book if row["seed"] not in known and row["cold_verified"]
               and row["end"]["status"]=="boss_entrance"]
    out = RAW/"sn-source-boss"/str(time_ns())
    out.mkdir(parents=True)
    begun = perf_counter()
    end = datetime.fromisoformat(CLOCK["run"])
    todo = {}
    for offset in range(0,len(missing),6):
        if (end-datetime.now().astimezone()).total_seconds() < 180:
            break
        with ThreadPoolExecutor(6) as pool:
            chunk = missing[offset:offset+6]
            receipts = pool.map(lambda row:verified_solo(row,out/str(row["seed"])),chunk)
            for row,proof in zip(chunk,receipts,strict=True):
                todo[row["seed"]] = proof
                save(out/f"{row['seed']}.json",proof)
    rows = []
    for row in book:
        seed = row["seed"]
        if seed in known:
            val = known[seed]
            item = {"status":"boss1_clear" if val["win"] else "death", "outcome":val,"reuse":"formal pair or official solo"}
        elif seed in todo and todo[seed]["verified"]:
            proof = todo[seed]
            item = {"status":"boss1_clear" if proof["outcome"]["win"] else "death","proof":proof}
        elif row["end"]["status"]=="death" and row["cold_verified"]:
            item = {"status":"death","reason":"source died before Boss","reuse":"official source cold tape"}
        else:
            item = {"status":"unresolved","reason":todo.get(seed) or row["end"]}
        rows.append({"seed":seed,**item})
    save(OUT/"full-sn-status.json",{"wall_s":perf_counter()-begun,"assigned":len(rows),"results":rows})


if __name__=="__main__":
    close_sources()
