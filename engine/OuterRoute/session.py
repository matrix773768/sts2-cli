"""Single-session, full native P2 runner. All mutable fight services live in one worker."""

from concurrent.futures import ProcessPoolExecutor
import gc
import hashlib
import json
import multiprocessing
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time

from .policy import P2, ROOT, TABLE_HASH, TAGS_HASH, checked

CONFIG = ROOT / "configs" / "rep-outer-official.json"
BATTLE_HASH = "8833d1c57bc553f31c9f96a2a8f9960481f1ae06569a44b87e6798c845b97973"
BINARY_HASH = "e3bae83687ef02f1df9d8f8518ac33db5e6939c93d61282f3987ccd7be543fd5"
TAG = 26121911
ARM = "P2"


def validate(spec):
    if not __debug__:
        raise RuntimeError("The native FULL verifier requires Python assertions")
    if (spec["schema"], spec["id"], spec["acts"], spec["beta"], spec["validation"]) != (
            "sts2.rep.outer-policy.v1", ARM, [1, 2], 1., "FULL"):
        raise ValueError("unsupported outer policy")
    base = checked(ROOT / "configs/rep-battle-official.json", BATTLE_HASH)
    if (spec["battle_sha256"] != BATTLE_HASH or spec["kernel"] != base["id"] or base["id"] != "B2-NBC"
            or spec["fallback"] != base["outside_identity"]
            or spec["combat"] != "ALL96-26121911"
            or spec["scope"] != ["route", "ordinary_rest_or_smith"]
            or spec["hard_rooms"] != ["act2/Elite", "act2/Boss"]
            or spec["table_sha256"] != TABLE_HASH or spec["tags_sha256"] != TAGS_HASH
            or spec["collector"]["sha256"] != BINARY_HASH):
        raise ValueError("inconsistent P2 configuration")
    for field in ("version", "player", "ascension", "save_load"):
        if spec[field] != base[field]:
            raise ValueError(field)
    proof = checked(ROOT / spec["confirmation"]["path"], spec["confirmation"]["sha256"])
    if (proof["assigned"] != 1024 or proof["verified_tapes"] != 1024
            or proof["verified"] + proof["unknown"] != proof["assigned"]
            or proof["unknown"] != len(proof["action_limits"])
            or proof["table"] != TABLE_HASH or proof["combat"] != spec["combat"]
            or proof["arm"] != ARM or proof["parity_worlds"] != 1024):
        raise ValueError("incomplete P2 evidence")
    for name, digest in proof["deployment"].items():
        data = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"deployment identity changed: {name}")
    return spec


def _outside(seed, world, scope, *, act2):
    """Check the played menu against a fresh native transcript, including unmodified choices."""
    backend.outside(seed, world, scope, act2=act2)
    pending = {m["step"]: (m, q) for m, q in zip(lab.bridge.requests, lab.od_inputs, strict=True)}
    if len(pending) != len(lab.od_inputs):
        raise ValueError("duplicate callback")
    for row in world["rows"]:
        step, native, d = row["step"], row["action"], row["ov"]
        if d["kind"] in ("route", "rest"):
            m, q = pending.pop(step)
            assert m["choice"] == native and m["base"] == d["base"] and q["step"] == step
            assert q["public"] == row["ov_pre"] and q["decision"] == d
            assert q["legal"] == row["menu"] and q["mask"] == row["mask"]
            assert q["nodes"] == world["maps"][row["pre"]["map"]]
            assert q["seen"] == [[f["floor"], f["room"], f["enc"]] for f in world["settled"]
                                 if f["entry_step"] < step]
        else:
            assert native == d["base"]
        if d["kind"] == "fixed":
            continue
        options = d["candidates"]
        assert len(set(v["id"] for v in options)) == len(options)
        assert all(v["id"] != row["mask"] and v["action"] == row["menu"][v["id"]] for v in options)
        chosen, = [v for v in options if v["id"] == native]
        if chosen["projection"]:
            assert all(row["ov_post"][k] == v for k, v in chosen["projection"].items())
        if d["kind"] == "route":
            assert all(v["node"] in row["ov_pre"]["moves"] for v in options)
            assert world["maps"][row["pre"]["map"]][chosen["node"]][0] == row["ov_post"]["pos"]
    assert not pending


def _start(spec, workspace):
    global lab, backend, policy, runner
    validate(spec)
    # Import the certified native bridge only inside the child. No campaign is opened.
    sys.path.insert(0, str(ROOT / "experiments" / "outer-deploy-1"))
    import od_live as backend
    import od_run as runner
    policy = P2()
    runner.live = backend
    co = backend.co
    collector = co.open_pin(spec["collector"])
    co.binary = lambda: collector
    if co.WEIGHT["ckpt"] != spec["value"]:
        raise ValueError("unrecognized W40-TD checkpoint")
    if backend.readj(backend.CO / "train/frozen.json")["models"][0] != spec["actor"]:
        raise ValueError("unrecognized ALL96 actor")
    backend.service1.work = lambda: Path(workspace)
    co.natural({TAG: spec["actor"]})
    lab = backend.nv.LAB
    assert lab.ids[backend.W] == spec["value_hash"] and co.signatures[TAG] == spec["actor_hash"]
    lab.verify_outside = _outside
    native_run = lab.bridge.run

    def choose(q):
        start = time.perf_counter_ns()
        result = policy.decide(q)
        lab.od_cost += time.perf_counter_ns() - start
        lab.od_inputs.append(q)
        return result

    def run(job, *args, **kwargs):
        lab.bridge.controller = choose
        return native_run(dict(job, od=True, od_cards=False, or_menu=True, or_pc=True), *args, **kwargs)

    lab.bridge.run = run


def check_open(w, replay):
    """Validate a capped prefix, keeping the unfinished combat separate from settled fights."""
    if w["status"] != "Truncated" or w["steps"] != 2500:
        raise RuntimeError("unexpected nonterminal state")
    assert replay["seed"] == w["world"] and replay["steps"] == len(w["tape"]) == w["steps"]
    assert replay["open"] and not replay["death"] and not replay["victory"]
    assert replay["end"] == w["ov_end"] and replay["fingerprint"] == w["hash"]
    assert replay["count"] == len(w["settled"]) + 1 == len(w["ov_fights"])
    assert w["ov_end"]["act"] == 2 and w["ov_end"]["phase"] == "Combat"
    completed = [f for f in w["settled"] if f["floor"] > 16]
    snapshots = {x["step"]: x["entry"] for x in w["ov_fights"]}
    for a, b in zip(completed, replay["fights"], strict=True):
        assert snapshots[a["entry_step"]] == b["permanent"]
        data = dict(a, deck=[w["cards"][i] for i in a["deck"]])
        traced = dict(b, cs=[c[:2] for c in b["cs"]])
        assert all(traced[k] == v for k, v in data.items())
    assert w["ov_fights"][-1]["step"] < len(w["tape"])


def run_full(bridge, seed):
    """Keep FULL and native retracing. An action limit never becomes a death or a win."""
    import orjson
    native = bridge.nv.LAB
    bridge.paired.select(bridge.W)
    native.co = ("ALL", 96, TAG)
    native.extract = {}
    native.arm = ARM
    native.od_inputs = []
    native.od_cost = 0
    before = bridge.arena.cpu()
    a = native.evaluation_world(seed, "Adapt")
    if not a["verified"] or a["verification"] != "FULL":
        raise RuntimeError((seed, a["status"], a.get("error")))
    a.update(lanes=dict(native.calls), network=native.ids[bridge.W], policy_ns=native.policy_ns, od_ns=native.od_cost)
    assert bridge.service1.valid(a, bridge.W)
    w = a["world"]
    reader = bridge.paired.TRACE
    if a["status"] == "ActionLimit":
        reader.p.stdin.write(orjson.dumps(dict(seed=seed, tape=w["tape"])) + b"\n")
        reader.p.stdin.flush()
        check_open(w, orjson.loads(reader.p.stdout.readline()))
    elif a["status"] in ("Death", "Boss2Clear"):
        bridge.rp_collect.same(w, reader.run(seed, w["tape"]))
    else:
        raise RuntimeError((seed, a["status"]))
    for z in w["search_log"]:
        if "co" in z:
            assert z["co"]["actor"] == TAG and z["co"]["limit"] == 96 and z["stats"]["steps"] <= 96
    a.update(inputs=native.od_inputs, cpu=bridge.arena.cpu() - before)
    return a


def _actual(seed, trace):
    import orjson
    started = time.perf_counter()
    policy.begin()
    a = run_full(backend, seed)
    settled = a["status"] in ("Death", "Boss2Clear")
    w = a["world"]
    fingerprint = hashlib.sha256(orjson.dumps(
        runner.core(a), option=orjson.OPT_SORT_KEYS | orjson.OPT_NON_STR_KEYS)).hexdigest()
    result = a["result"]
    result.update(arm="B2-NBC", outer=ARM, combat="ALL96-26121911", seed=seed, status=a["status"],
                  verified=settled, prefix_verified=True, verification="FULL" if settled else "FULL-prefix",
                  wall_s=time.perf_counter()-started,
                  clear1=bool(w["act2_milestones"]["boss1"]), clear2=a["status"] == "Boss2Clear" if settled else None,
                  signature=fingerprint, model_requests=a["model_requests"], proof=a["proof"],
                  od_ns=a["od_ns"], run_end=w["ov_end"])
    if not trace:
        w = {k: v for k, v in w.items() if k not in ("search_log", "future_history")}
        result = {k: v for k, v in result.items() if k not in ("b_receipts", "c_receipts", "recorded_queries")}
    gc.collect()
    return w, result


class Official:
    """Official two-act interface. Use as a context manager or call close()."""

    def __init__(self, *, manifest=CONFIG):
        self.identity = validate(json.loads(Path(manifest).read_bytes()))
        self._work = TemporaryDirectory(prefix="sts2-official-p2-")
        self._pool = ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("spawn"),
                                         initializer=_start, initargs=(self.identity, self._work.name))

    def actual(self, seed, trace=False):
        if type(seed) is not int or not 0 <= seed < 2**32:
            raise ValueError("expected an unsigned 32-bit world identifier")
        return self._pool.submit(_actual, seed, trace).result()

    def close(self):
        self._pool.shutdown(wait=True, cancel_futures=True)
        self._work.cleanup()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
