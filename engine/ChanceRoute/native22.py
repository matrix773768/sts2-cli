"""Room routing, native short quotes, and post-run independent proofs."""
from collections import Counter
from statistics import fmean
from time import perf_counter, perf_counter_ns
import traceback

from paths22 import CHANCE21, ORDINARY, RAW_ROUTE, REPO, ROUTE, configure, open_pin, read
from chance_runtime import Proof, Runtime
from live_runtime import normalize, proof_job
from native21 import HARD, Session, certified_quotes, first_world_key, make_root, summarize
from pipeline import Lane, Native, digest, p
from protocol2 import make_keys, ordered_candidates, read_quotes


def fight_job(seed, prefix, fight):
    return p.full(seed, task="C", prefix=prefix, floor=fight["floor"], enc=fight["enc"],
                  room=fight["room"], act=1, boss=fight["boss"], pct=0, measure_prefix=True)


def pick(quotes, candidates):
    best = max(quotes, key=quotes.__getitem__) if "F" in quotes else "F"
    if best != "F" and quotes[best] - quotes["F"] <= 1:
        best = "F"
    return next(row["path"][0] for row in candidates if row["id"] == best)


class RouteSession(Session):
    def __init__(self, raw=RAW_ROUTE, revision="new", cached_proof=False, host_profile=False):
        configure(raw)
        build = read(ROUTE / "build.json") if revision == "new" else read(CHANCE21 / f"build-r{revision}.json")
        self.exec = open_pin(build["binary"])
        self.host_profile = host_profile
        pedigree = build["previous"] if revision == "new" else build
        proof_pin = pedigree["previous"]["parent"]["proof"]
        if cached_proof:
            accepted = read(ROUTE / "cached-proof-acceptance.json")
            selected = read(ROUTE / "cached-proof-build.json")
            assert accepted["passed"] and selected["prior"] == proof_pin and selected["binary"] == accepted["binary"]
            proof_pin = selected["binary"]
        self.proof_exec = open_pin(proof_pin)
        self.bridge = Native(self.exec, True)
        self.proof = Proof(self.proof_exec, False)
        self.act_proof = Proof(p.AUDIT, False)
        self.lanes = {k: Lane("O96", "compact") for k in ("JB", "B40")}
        route = read(REPO / "experiments/m1-rep-17-capacity-1e/first/act1-route-policy.json")
        jb = p.torch.load(open_pin(route["jb"]), map_location="cpu", weights_only=False)
        hw = p.torch.load(open_pin(route["hard"]), map_location="cpu", weights_only=True)
        assert hw["identity"]["arm"] == "B40" and hw["identity"]["updates"] == 98304
        self.lanes["JB"].sc.model.load_state_dict(jb["model"], strict=True)
        self.lanes["B40"].sc.model.load_state_dict(hw["weights"], strict=True)
        self.audit = Runtime()
        self.audit.proof.close()
        self.audit.workers.remove(self.audit.proof)
        self.audit.proof = self.proof

    def score_lane(self, message, arm, use_hard):
        return self.lanes["OLD" if arm == "OLD" else "B40" if use_hard else "JB"]

    def run(self, job, arm, *, trace=False, budget=96):
        exchange = self.begin_exchange(job, arm, trace=trace, budget=budget)
        request, score, extra, clocks = next(exchange)
        result = self.bridge.run(request, score, extra, clocks)
        try:
            exchange.send(result)
        except StopIteration as done:
            return done.value
        raise RuntimeError("route requested a second native exchange")

    def begin_exchange(self, job, arm, *, trace=False, budget=96):
        """Own the public B/C policy state across a collection exchange."""
        full = job["task"] == "A"
        prefix = job.get("prefix", [])
        scoped = job.get("outer_query") or {}
        natural_offset = len(scoped["prefix"]) if scoped.get("tp8_natural") is True else 0
        natural_offset += len(scoped.get("tp8_resume") or ())
        key_offset = len(prefix) + natural_offset
        guarded = arm in {"GB2", "GD40", "GJ", "GB0", "GD2", "NEW"}
        route = arm in {"B2", "B2-NB", "B2-NBC", "GB2"}
        on_all = arm == "JBK2"
        req = dict(job, open=True, search=True, transition_limit=budget, audit_root=False, profile1=True,
                   chance_cached=True, chance_full=full, chance_track=not full, chance_trace=trace,
                   chance_online=on_all or arm in {"NEW", "D2", "GD2"}, chance_hard=route,
                   chance_ordinary=arm in {"B2-NB", "B2-NBC"}, first_ordinary=arm == "B2-NBC")
        if guarded:
            req["ending_budget"] = 32
        if arm == "NEW":
            assert not full and job["room"] in HARD
            req["bootstrap_reference"] = True
        if trace:
            req["detail"] = True
        b_receipts, c_receipts = [], []
        awaiting = []
        offer_state = None
        clocks = Counter()
        for lane in self.lanes.values():
            lane.clock = Counter()

        def extra(message):
            nonlocal offer_state
            if "chance_key_request" in message:
                step = message["chance_key_request"]
                keys = first_world_key(job["seed"], key_offset + step)
                awaiting.append((step, keys))
                return keys
            if "first_offer" in message:
                t = perf_counter_ns() if self.host_profile else 0
                assert full and arm == "B2-NBC" and offer_state is None
                offer = message["first_offer"]
                assert offer["room"] in ORDINARY and offer["entry_step"] + len(offer["tape"]) == offer["step"]
                root = dict(id=f'{job["seed"]}:{natural_offset + offer["step"]}', job=job)
                candidates = ordered_candidates(offer)[:4]
                keys = make_keys(root, "online-C", 2)
                offer_state = offer, root, candidates, keys
                if self.host_profile:
                    clocks["c_host_offers_ns"] += perf_counter_ns()-t
                return dict(actions=[c["path"][0] for c in candidates], keys=keys)
            if "first_quotes" in message:
                t = perf_counter_ns() if self.host_profile else 0
                assert offer_state is not None
                offer, root, candidates, keys = offer_state
                offer_state = None
                lane = self.lanes["JB"]
                measure = ("c_forward_ns", "c_encode_pack_other_ns")
                before = [lane.clock[k] for k in measure] if self.host_profile else ()
                rows = read_quotes(message, candidates, root, keys, lane, offer["deck"])
                if self.host_profile:
                    for name, v in zip(measure, before, strict=True):
                        clocks["C_quotes_"+name] += lane.clock[name]-v
                raw = (row for batch in message["first_quotes"] for row in batch["rows"])
                for (row, _), physical in zip(rows, raw, strict=True):
                    if "rejected_public_fields" in physical:
                        row["rejected_public_fields"] = physical["rejected_public_fields"]
                # The live admission uses only native public clone, binding and boundary checks.
                # The independent run replays all admitted samples and rederives this choice.
                quotes = certified_quotes([(dict(r, verified=proof is not None), proof) for r, proof in rows], candidates)
                chosen = pick(quotes, candidates)
                barrier = next(x for x in offer["prefixes"] if x.get("reference") and "event" in x)
                c_receipts.append(dict(step=offer["step"], entry=offer["entry_step"], room=offer["room"],
                    actor=offer["actor"], chosen=chosen, applied=chosen != offer["actor"], estimates=quotes,
                    candidates=candidates, mechanism=barrier["event"] + "/" + barrier["binding"]["kind"],
                    public=digest((offer["board"], offer["masked"], offer["deck"])), samples=[r for r, _ in rows]))
                if self.host_profile:
                    clocks["c_host_quotes_ns"] += perf_counter_ns()-t
                return chosen
            return self.lanes["JB"].outer(message)

        def score(message):
            room = message["room"]
            use_hard = ((route or arm in {"B0", "GB0"}) and room in HARD) or arm in {"NEW", "D40", "GD40", "D2", "GD2"}
            lane = self.score_lane(message, arm, use_hard)
            best, values = lane.score(message)
            root = message.get("chance_root")
            if root is None:
                return best, values
            t = perf_counter_ns() if self.host_profile else 0
            measure = ("c_forward_ns", "c_encode_pack_other_ns")
            before = [lane.clock[k] for k in measure] if self.host_profile else ()
            step, keys = awaiting.pop()
            assert step == root["entry_step"] + len(root["tape"])
            assert (room in HARD or room in ORDINARY or on_all) and [r["key"] for r in message["chance_samples"]] == keys
            rows = []
            for raw in message["chance_samples"]:
                row = normalize(raw, lane, message["deck"], root["actor"])
                if "rejected_public_fields" in raw:
                    row["rejected_public_fields"] = raw["rejected_public_fields"]
                rows.append(row)
            quote = None if any("failure" in r for r in rows) else fmean(r["quote"] for r in rows)
            applied = quote is not None and values[best] - quote > 1
            b_receipts.append(dict(step=step, entry=root["entry_step"], room=room, actor=root["actor"],
                quote=quote, applied=applied, chosen=best, samples=rows, path=message["c_menu"][best]["actions"],
                board=digest((root["board"], root["masked"], message["deck"]))))
            if self.host_profile:
                for name, v in zip(measure, before, strict=True):
                    clocks["B_quotes_"+name] += lane.clock[name]-v
                clocks["b_host_quotes_ns"] += perf_counter_ns()-t
            return (best + len(values) if applied else best), values

        start = perf_counter()
        world, answers, _ = yield req, score, extra, clocks
        seconds = perf_counter() - start
        assert not awaiting and offer_state is None
        scores = iter(answers)
        for query in world["search_log"]:
            if "chosen" in query or "score_only" in query:
                menu, _, values = next(scores)
                assert menu == query["options"]
                query["scores"] = values
        assert next(scores, None) is None
        data = summarize(world, arm, seconds, dict(clocks, C_score={k: dict(v.clock) for k, v in self.lanes.items()}),
                         b_receipts, c_receipts)
        data.update(b_conditional_samples=sum(len(q["samples"]) for q in b_receipts), c_inline_proof_s=0)
        if trace:
            data.update(recorded_queries=world["search_log"], public_steps=world["rows"])
        return world, data

    def verify_world(self, world, job, data):
        try:
            start = perf_counter()
            compact = p.native.compact(world)
            proof, = p.tape_audit.verify([compact], p.AUDIT, simulator=lambda jobs, _: self.act_proof.check(jobs))
            data["act_proof_s"] = perf_counter() - start
            # Independent audit exposes entries for both settled and unfinished fights.
            entries = {e[0]: dict(floor=e[1], enc=e[2], room=e[3], boss=e[4]) for e in proof["entries"]}
            tape = world["tape"]
            prepared = {"b": [], "c": []}
            for kind in prepared:
                for q in data[kind + "_receipts"]:
                    fight = entries[q["entry"]]
                    assert fight["room"] == q["room"]
                    root = make_root(fight_job(job["seed"], tape[:q["step"]], fight), tape[:q["step"]])
                    for row in q["samples"]:
                        prepared[kind].append((row, proof_job(root, row)))
                    if kind == "c":
                        assert tape[q["step"]] == q["chosen"]
                    elif q["applied"]:
                        log = next(m for m in world["search_log"] if m["step"] == q["step"])
                        guard = log.get("ending_recovery")
                        path = log["options"][guard["executed"]]["actions"] if guard else q["path"]
                        actual = tape[q["step"]:q["step"] + len(path)]
                        assert actual and actual == path[:len(actual)]
            for kind, buffer in prepared.items():
                data[kind + "_proof_s"] = self.audit.verify(buffer)
                assert all(pf is None or row["verified"] for row, pf in buffer), f"{kind} independent conditional replay"
            for q in data["c_receipts"]:
                estimates = certified_quotes([(r, True if r["verified"] else None) for r in q["samples"]], q["candidates"])
                assert estimates == q["estimates"] and pick(estimates, q["candidates"]) == q["chosen"]
            data.update(verified=True, proof=proof, world=compact,
                        conditional_proof_s=data["b_proof_s"] + data["c_proof_s"],
                        b_label_verified=sum(r["verified"] for r, _ in prepared["b"]),
                        c_label_verified=sum(r["verified"] for r, _ in prepared["c"]))
        except Exception:
            data["failure"] = traceback.format_exc()
            self.reset()
        return data
