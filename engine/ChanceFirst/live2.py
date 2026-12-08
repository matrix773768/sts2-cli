"""Prospective actual battles and a separate Hard-only K2 factorial."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from multiprocessing.util import Finalize
from statistics import fmean
from time import perf_counter, time
import traceback

from paths2 import OUT, PREVIOUS, RAW, REPO, configure, cutoff, open_pin, pin, read, save, sha
from analysis1 import clustered_hard
from chance_analyze import clustered
from chance_design import rank, room
from chance_runtime import Runtime
from guard import cpu
from live_runtime import LiveLane
from pipeline import Lane, Native, digest, p
from protocol2 import make_keys, ordered_candidates, quotes, read_quotes

WORKER = None
REVISION = None


class FirstBridge(Native):
    """The existing live B callback sees the original native wire protocol."""
    def run(self, job, score, outer, clock, *, capture=False):
        owner = self.owner
        config = owner.first_config
        owner.first_receipts = []
        pending = None

        def extra(message):
            nonlocal pending
            if "first_offer" in message:
                assert pending is None and config is not None
                offer = message["first_offer"]
                selected = ordered_candidates(offer)[:4]
                prefix = job["prefix"]+offer["tape"]
                root = dict(id=f'{job["seed"]}:{len(prefix)}', job=dict(job, prefix=prefix))
                keys = make_keys(root, "online-C", config["k"])
                pending = root, offer, selected, keys
                return dict(actions=[r["path"][0] for r in selected], keys=keys)
            if "first_quotes" in message:
                root, offer, selected, keys = pending
                counted = perf_counter()
                buffer = read_quotes(message, selected, root, keys, owner.lanes["JB"], offer["deck"])
                for r, proof in buffer:
                    if proof is None:
                        r["verified"] = False
                proof_s = owner.conditional.verify(buffer)
                estimates = quotes(buffer, selected, len(keys))
                fallback = offer["actor"]
                best = max(estimates, key=estimates.__getitem__) if "F" in estimates else None
                chosen = fallback if best is None or estimates[best]-estimates["F"] <= config["margin"] else next(
                    r["path"][0] for r in selected if r["id"] == best)
                first = next((q for q in offer["prefixes"] if q.get("reference") and "event" in q), None)
                mechanism = first["event"]+"/"+first["binding"]["kind"] if first else "nonrandom"
                owner.first_receipts.append(dict(id=root["id"], step=len(offer["tape"]), actor=fallback,
                     chosen=chosen, applied=chosen!=fallback, estimates=estimates, candidates=selected,
                     public=digest((offer["board"], offer["masked"], offer["deck"])),
                     samples=[r for r,_ in buffer], proof_s=proof_s, host_s=perf_counter()-counted,
                     mechanism=mechanism))
                pending = None
                return chosen
            return outer(message)

        w, menus, cap = super().run(dict(job, first_live=bool(config)),score,extra,clock,capture=capture)
        assert pending is None
        owner.c_queries = sum(m["count"] == 0 and "chosen" not in m for m in w["search_log"])
        if config:
            gates = [m for m in w["search_log"] if m["count"] == 0 and m["legal"]>1]
            assert len(gates) == len(owner.first_receipts)
            for q,r in zip(gates,owner.first_receipts,strict=True):
                assert q["step"] == r["step"] and q["actor"] == r["actor"]
                assert q.get("first_override",r["actor"]) == r["chosen"]
        return w, menus, cap


class Online(LiveLane):
    def __init__(self, stage, revision):
        configure()
        exe = open_pin(read(OUT/f"build-r{revision}.json")["binary"] if stage == "live" else
                       read(PREVIOUS/"build.json")["binary"])
        self.conditional = Runtime()
        self.conditional.profiles = {}
        self.bridge = FirstBridge(exe, True)
        self.bridge.owner = self
        self.first_config = None
        self.lanes = {"JB": Lane("O96","compact")}
        self.lanes["JB"].sc.model.load_state_dict(self.conditional.model, strict=True)
        if stage in ("factor", "pressure"):
            self.lanes["B40"] = Lane("O96","compact")
            pin_ = read(REPO/"experiments/m1-rep-17-capacity-1e/first/act1-route-policy.json")["hard"]
            state = p.torch.load(open_pin(pin_), map_location="cpu", weights_only=True)
            assert state["identity"]["arm"] == "B40" and state["identity"]["updates"] == 98304
            self.lanes["B40"].sc.model.load_state_dict(state["weights"], strict=True)

    def compare(self, entry, name, options):
        axes = options.copy()
        self.first_config = axes.pop("first", None)
        r = self.fight(entry, name, **axes)
        receipts = self.first_receipts
        chosen = [q for q in receipts if q["applied"]]
        if r["verified"]:
            assert all(r["actions"][c["step"]][1] == c["chosen"] for c in receipts)
        r.update(c_queries=self.c_queries, c_candidates=len(receipts), c_overrides=len(chosen), c_receipts=receipts,
                 c_proof_s=sum(q["proof_s"] for q in receipts), c_samples=sum(len(q["samples"]) for q in receipts),
                 c_uncertified=sum(not s["verified"] for q in receipts for s in q["samples"]))
        if r["verified"]:
            r["actor_fallback"] -= len(chosen)
        return r


def init(stage, revision):
    global WORKER, REVISION
    REVISION = revision
    WORKER = Online(stage, revision)
    Finalize(None, WORKER.close, exitpriority=20)


def run_one(entry, arms, stage):
    name = entry["key"]
    file = RAW/"actual"/stage/(name+".json.gz")
    if file.exists():
        return pin(file), read(file)
    schedule = list(arms)
    shift = rank("chance2-battle-order", stage, name)[0] % len(schedule)
    start = perf_counter()
    values = {}
    result = dict(entry=entry, values=values)
    try:
        for arm in schedule[shift:]+schedule[:shift]:
            values[arm] = WORKER.compare(entry,arm,arms[arm])
        if stage != "pressure":
            baseline = values[schedule[0]]
            if baseline["verified"]:
                assert [x[1] for x in baseline["actions"]] == entry["baseline_actions"]
    except Exception:
        result["error"] = traceback.format_exc()
        WORKER.close()
        init(stage, REVISION)
    result["wall_s"] = perf_counter()-start
    save(file, result)
    return pin(file), result


def dispatch(entries, arms, stage, lanes, revision):
    before, start = cpu(), perf_counter()
    pending = {}
    todo = iter(entries)
    finished = []

    def send(pool):
        if time()+60 >= cutoff("assignment"):
            return
        entry = next(todo,None)
        if entry is not None:
            pending[pool.submit(run_one,entry,arms,stage)] = entry["key"]

    with ProcessPoolExecutor(lanes,initializer=init,initargs=(stage,revision)) as pool:
        for _ in range(lanes):
            send(pool)
        while pending:
            done,_ = wait(pending,return_when=FIRST_COMPLETED)
            for f in done:
                ref,r = f.result()
                assert r["entry"]["key"] == pending.pop(f)
                finished.append((ref,r))
                if len(finished)%24 == 0 or "error" in r:
                    print(stage,len(finished),len(entries),round(perf_counter()-start),
                          r.get("error","")[-900:],flush=True)
                send(pool)
    return finished, dict(cpu_s=cpu()-before, wall_s=perf_counter()-start, workers=lanes)


def summary(records, arms, comparisons):
    valid = [r for r in records if "error" not in r and all(r["values"].get(a,{}).get("verified") for a in arms)]
    report = {}
    for scope in ("all","Hard","Elite","Boss","Ordinary"):
        rows = [r for r in valid if scope=="all" or scope=="Hard" and room(r["entry"]["job"])!="Ordinary"
                or room(r["entry"]["job"])==scope]
        if not rows:
            continue
        outs = {}
        for arm in arms:
            ps = [r["values"][arm] for r in rows]
            sums = {k:sum(p[k] for p in ps) for k in ("wall_s","c_proof_s","potions","queries","b_roots",
                 "c_queries","c_candidates","c_overrides","actor_fallback","quotes_verified","quotes_failed",
                 "c_samples","c_uncertified","delay_count","steps")}
            outs[arm] = dict(hp=fmean(p["hp"] for p in ps), deaths=sum(not p["win"] for p in ps),
                             longest_delay=max(p["longest_delay"] for p in ps),
                             delays32=sum(p["longest_delay"]>=32 for p in ps), **sums)
        pairs = {}
        for a,b in comparisons:
            desc = [(r["entry"]["job"]["seed"],r["values"][a],r["values"][b]) for r in rows]
            vals = [x["hp"]-y["hp"] for _,x,y in desc]
            stats = clustered_hard(rows,vals) if scope=="Hard" else clustered([(p[0],v) for p,v in zip(desc,vals)])
            pairs[a+"-"+b] = dict(gain=stats, rescued=sum(x["win"] and not y["win"] for _,x,y in desc),
                                  added=sum(y["win"] and not x["win"] for _,x,y in desc))
        if set(arms)=={"J0","J2","B0","B2"}:
            vals = [r["values"]["B2"]["hp"]-r["values"]["B0"]["hp"]-
                    r["values"]["J2"]["hp"]+r["values"]["J0"]["hp"] for r in rows]
            pairs["interaction"] = clustered_hard(rows,vals) if scope=="Hard" else clustered(
                [(r["entry"]["job"]["seed"],v) for r,v in zip(rows,vals)])
        report[scope] = dict(n=len(rows), arms=outs, pairs=pairs)
    return report


def mechanisms(records):
    first_actual = defaultdict(list)
    attempts = defaultdict(Counter)
    for r in records:
        if "error" in r or not all(r["values"].get(a,{}).get("verified") for a in ("A","B","C")):
            continue
        c,b = r["values"]["C"],r["values"]["B"]
        gates = c["c_receipts"]
        for q in gates:
            totals = attempts[q["mechanism"]]
            totals.update(attempts=1, changed=q["applied"], certified=len(q["estimates"]), samples=len(q["samples"]))
        first = next((q for q in gates if q["applied"]),None)
        if first:
            first_actual[first["mechanism"]].append((r["entry"]["job"]["seed"],c["hp"]-b["hp"]))
    return {k:dict(counts=v,first_divergence_gain=clustered(first_actual[k])) for k,v in attempts.items()}


def main(stage, lanes, revision):
    if stage == "live":
        gate = read(OUT/"online-gate.json")
        assert gate["passed"], "online C requires independent development-gate approval"
        arms = {"A":{}, "B":{"k":2}, "C":{"k":2,"first":gate["config"]}}
        comparisons = (("C","B"),("B","A"),("C","A"))
    else:
        arms = {"J0":{}, "J2":{"k":2}, "B0":{"model":"B40"}, "B2":{"model":"B40","k":2}}
        comparisons = (("B2","B0"),("J2","J0"),("B0","J0"),("B2","J0"))
    if stage == "pressure":
        source = REPO/"experiments/m1-rep-14-loop-2-large/failure-witness.json"
        parent = read(source)["cases"][0]
        prior = read(open_pin(parent["record"]))
        entries = [dict(prior["entry"], key="4254803293-pressure")]
    else:
        source, = OUT.glob(f"source-{stage}-*.json.gz")
        entries = read(source)["entries"]
    lock = dict(stage=stage,source=sha(source),stage_targets=len(entries),arms=arms,
                panels=Counter(room(x["job"]) for x in entries), comparisons=comparisons)
    if stage == "live":
        lock["dev_gate"] = sha(OUT/"online-gate.json")
    save(OUT/f"{stage}-lock.json",lock)
    done,timing = dispatch(entries,arms,stage,lanes,revision)
    records = [r for _,r in done]
    out = dict(planned=len(entries),completed=len(records),files=[r for r,_ in done],timing=timing,
               results=summary(records,arms,comparisons),
               failures=[dict(entry=r["entry"]["key"],error=r.get("error"),
                              status={a:x["status"] for a,x in r["values"].items()})
                         for r in records if "error" in r or not all(
                             r["values"].get(a,{}).get("verified") for a in arms)])
    if stage=="live":
        out["mechanisms"] = mechanisms(records)
    save(OUT/f"{stage}-live.json",out)


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("stage",choices=("factor","live","pressure"))
    parser.add_argument("--lanes",type=int,default=8)
    parser.add_argument("--revision",default="2")
    args = parser.parse_args()
    main(args.stage,args.lanes,args.revision)
