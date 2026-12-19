"""Produce complete natural traces and separately certified terminal-build assays."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from time import perf_counter, time
import traceback

from ov_paths import DOMAINS, OUT, RAW, deadline, lineage, open_pin, pin, read, save, sha
from official20 import ARM, BattleKernel
from runtime20 import Lab, natural
from native22 import Native, Proof, digest, p
from native21 import ACT_TERMINAL

BEHAVIOR = (0, 20, 0, 50)
BOSSES = {"VANTOM_BOSS": ("Vantom",), "CEREMONIAL_BEAST_BOSS": ("CeremonialBeast",),
          "THE_KIN_BOSS": ("KinPriest", "KinFollower", "KinFollower"),
          "LAGAVULIN_MATRIARCH_BOSS": ("LagavulinMatriarch",), "SOUL_FYSH_BOSS": ("SoulFysh",),
          "WATERFALL_GIANT_BOSS": ("WaterfallGiant",)}
PERSISTENT = ("deck", "instances", "relics", "native_counters", "potions", "potion_slots", "belt",
              "max", "gold", "region", "act", "floor", "boss", "ascension", "monster_visits", "elite_visits")
PROJECTION = ("deck", "hp", "max", "gold", "relics", "potions", "potion_slots", "belt")


def key(tag, role, index):
    return int.from_bytes(sha256(f"outer2/{tag}/v1/{role}/{index}".encode()).digest()[:8], "little")


def assignment(role, index):
    start, size = DOMAINS[role]
    assert 0 <= index < size
    return dict(role=role, index=index, seed=start + index, epsilon=BEHAVIOR[index % len(BEHAVIOR)],
                explore_key=key("behavior", role, index), boss_key=key("terminal-assay", role, index))


def boss_z(enc, roster, terminal, win):
    roster_key = tuple(sorted(r[0] for r in roster))
    assert roster_key == tuple(sorted(BOSSES[enc])), (enc, roster)
    if win:
        return 1.0
    # The Kin's two starting followers are independent primary combatants.
    # Unrelated summons have distinct names and are excluded from the total.
    remaining = 0
    maximum = 0
    for name, expected in Counter(roster_key).items():
        bars = [m for kind, _, m in roster if kind == name]
        last = [(h, m) for kind, h, m in terminal if kind == name]
        assert len(last) <= expected, (enc, terminal)
        if enc == "WATERFALL_GIANT_BOSS" and any(m == 999_999_999 for _, m in last):
            return .90  # First bar cleared; survival of the mandatory eruption failed.
        assert all(m > 0 and 0 <= h <= m for h, m in last), (enc, terminal)
        remaining += sum(min(h, m) for h, m in last)
        maximum += sum(bars)
    progress = max(0., min(1., 1 - remaining / maximum))
    return .90 * progress if enc == "WATERFALL_GIANT_BOSS" else min(progress, .999)


class ObservedNative(Native):
    def run(self, *args, **kwargs):
        result = super().run(*args, **kwargs)
        self.latest = result[0]
        return result


class Research(Lab):
    def __init__(self):
        import official20
        official20.RAW = RAW
        super().__init__()
        self.bridge.close()
        self.lab.close()
        self.check.close()
        self.exec = open_pin(read(OUT / "native-collector.json")["binary"])
        self.bridge = Native(self.exec, True)
        self.lab = ObservedNative(self.exec, True)
        self.check = Proof(open_pin(read(OUT / "native-proof.json")["binary"]), False)

    def trajectory(self, spec):
        job = p.full(spec["seed"], infer=True, extended=True, record=True, ov_record=True,
                     ov_epsilon=spec["epsilon"], ov_explore_key=spec["explore_key"])
        world, result = self.run(job, ARM)
        self.verify_world(world, job, result)
        assert result["verified"] and not result["invalid"], result.get("failure")
        result.pop("world", None)
        start = perf_counter()
        native, = self.check.check([p.full(spec["seed"], ov_transcript=world["tape"])])
        transcript = native["ov_transcript"]
        assert transcript["steps"] == world["steps"], transcript
        assert transcript["end"] == world["ov_end"]
        assert transcript["natural"] == world["ov_fights"]
        for raw, audit in zip(world["rows"], transcript["outside"], strict=True):
            assert all(raw[k] == audit[k] for k in ("step", "menu", "mask"))
            assert raw["ov_pre"] == audit["pre"] and raw["ov_post"] == audit["post"]
            decision = raw["ov"]
            actual = raw["action"]
            assert actual == world["tape"][raw["step"]] and actual != raw["mask"]
            if decision["kind"] == "fixed":
                assert decision["p"] == 1 and actual == decision["base"]
                continue
            choices = decision["candidates"]
            ids = [item["id"] for item in choices]
            n = len(ids)
            assert len(set(ids)) == n and {decision["base"], actual} <= set(ids)
            assert all(i != raw["mask"] and item["action"] == raw["menu"][i] for i, item in zip(ids, choices, strict=True))
            contain_base = actual == decision["base"]
            assert contain_base or spec["epsilon"] > 0
            numerator = spec["epsilon"] + (100 - spec["epsilon"]) * n * contain_base
            assert numerator == decision["numerator"] and 100 * n == decision["denominator"]
            assert abs(decision["p"] - numerator / (100 * n)) < 1e-14
            selected, = [c for c in choices if c["id"] == actual]
            if selected["projection"]:
                assert selected["projection"] == {k: audit["post"][k] for k in PROJECTION}, (raw, audit)
            elif decision["kind"] == "route":
                nodes = world["maps"][raw["pre"]["map"]]
                assert selected["node"] in audit["pre"]["moves"]
                assert nodes[selected["node"]][0] == audit["post"]["pos"], (raw, audit)
        assert (world["status"] == "Death") == (transcript["status"] == "Death")
        result["transcript_proof_s"] = perf_counter() - start
        boss = None
        boss_issue = None
        if world["status"] == "Death":
            q = dict(prefix=world["tape"], enc=world["boss"], hp="full", key=spec["boss_key"], terminal=True)
            try:
                boss = self.battle(spec["seed"], q, ARM)
                before = boss["entry"]["source"]
                assert all(before[k] == transcript["end"][k] for k in PERSISTENT), (before, transcript["end"])
                assert boss["entry"]["entry_hp"] == transcript["end"]["max"]
                if boss["verified"]:
                    physical = boss["actual_proof"].get("ov_enemies", [])
                    assert physical == self.lab.latest.get("ov_enemies", [])
                    boss["z"] = boss_z(q["enc"], boss["entry"]["boss_roster"], physical, boss["win"])
                else:
                    boss_issue = boss["status"]
            except Exception:
                boss_issue = traceback.format_exc()
        return dict(spec=spec, world=world, result=result, native_transcript=transcript, terminal_boss=boss,
                    boss_issue=boss_issue, status=world["status"], verified=True)


def parity(seed, actual):
    standard = BattleKernel()
    try:
        prior = natural(standard, seed)
    finally:
        standard.close()
    for k in ("tape", "status", "end", "settled", "picks", "all_card_picks"):
        assert prior["world"][k] == actual["world"][k], (seed, k)
    return dict(seed=seed, steps=prior["world"]["steps"], tape_sha256=digest(prior["world"]["tape"]), exact=True)


def run_lane(work):
    lane, count, specs, pilot = work
    session = Research()
    failures = 0
    try:
        for pos, spec in enumerate(specs[lane::count]):
            if time() >= deadline("confirm" if spec["role"] == "confirm" else "production"):
                break
            role, seed = spec["role"], spec["seed"]
            path = RAW / "source" / role / f"{seed}.json.gz"
            if path.exists():
                continue
            started = perf_counter()
            try:
                record = session.trajectory(spec)
                if pilot and spec["epsilon"] == 0 and spec["index"] < 16:
                    record["official_parity"] = parity(seed, record)
                record["seconds"] = perf_counter() - started
                save(path, record)
                if record["boss_issue"] and record["terminal_boss"] is None:
                    print(role, seed, "boss missing", str(record["boss_issue"])[-360:], flush=True)
                if (pos + 1) % 32 == 0:
                    print(role, "lane", lane, "completed", pos + 1, "last source", seed, flush=True)
            except Exception:
                failed = path.with_name(f"{seed}-failure-{time():.6f}.json")
                save(failed, dict(spec=spec, failure=traceback.format_exc()))
                print(role, seed, "failed", traceback.format_exc()[-650:], flush=True)
                failures += 1
                session.close()
                if failures >= 3 or pilot:
                    raise
                session = Research()
    finally:
        session.close()


def census(specs, open_outcomes):
    stats = Counter()
    sums = Counter()
    bosses = Counter()
    pins = []
    for spec in specs:
        path = RAW / "source" / spec["role"] / f'{spec["seed"]}.json.gz'
        if not path.exists():
            continue
        pins.append(dict(spec=spec, file=pin(path)))
        if not open_outcomes:
            continue
        row = read(path)
        stats[row["status"]] += 1
        stats["natural_entries"] += len(row["world"]["ov_fights"])
        stats["resolved"] += row["status"] in ACT_TERMINAL
        stats["parity"] += "official_parity" in row
        if row["terminal_boss"] and "z" in row["terminal_boss"]:
            stats["assays"] += 1
            bosses[row["world"]["boss"]] += 1
        for k, value in row["result"].items():
            if isinstance(value, (int, float)) and k.endswith("_s"):
                sums[k] += value
        sums["inclusive_s"] += row["seconds"]
    return dict(stats=dict(stats), bosses=dict(bosses), summed_seconds=dict(sums), pins=pins,
                assigned=len(specs), produced=len(pins))


def launch(role, count, lanes):
    pilot = role == "pilot"
    role = "train" if pilot else role
    specs = [assignment(role, i) for i in range(count)]
    if pilot:
        save(OUT / "lineage.json", lineage())
        save(OUT / "pilot-plan.json", specs)
    else:
        plan = read(OUT / "production-freeze.json")
        assert plan["sizes"][role] == count
        assert sha(OUT / "pilot.json") == plan["pilot_sha256"]
        save(OUT / f"plan-{role}.json", specs)
    started = perf_counter()
    work = [(lane, lanes, specs, pilot) for lane in range(lanes)]
    if lanes == 1:
        run_lane(work[0])
    else:
        with ProcessPoolExecutor(max_workers=lanes) as pool:
            list(pool.map(run_lane, work))
    summary = census(specs, role != "confirm")
    summary.update(wall_s=perf_counter() - started, lanes=lanes)
    save(OUT / ("pilot.json" if pilot else f"production-{role}.json"), summary)
    print({k: v for k, v in summary.items() if k != "pins"}, flush=True)


def freeze():
    from ov_features import query_lock
    pilot = read(OUT / "pilot.json")
    assert pilot["produced"] >= 128 and pilot["stats"]["resolved"] == pilot["produced"]
    assert pilot["stats"]["parity"] == 8 and pilot["stats"]["assays"] == pilot["stats"]["Death"]
    assert set(pilot["bosses"]) == set(BOSSES)
    rate = pilot["produced"] / pilot["wall_s"]
    capacity = (deadline("production") - time()) * rate * .90
    size = 8192 if capacity >= 8192 + 256 - pilot["produced"] else 4096
    assert capacity >= size + 256 - pilot["produced"], capacity
    sizes = dict(train=size, dev=256, confirm=512)
    spec = dict(sizes=sizes, pilot_sha256=sha(OUT / "pilot.json"), pilot_rate=rate,
                expected_train_dev_wall_s=(size + 256 - pilot["produced"]) / rate,
                conservative_train_dev_worlds=int(capacity), lanes=8, behavior_percent=[50, 25, 25],
                epsilon_assignment=BEHAVIOR, isolated_game_and_behavior_keys=True, bosses=BOSSES,
                waterfall=dict(first_bar=.90, eruption_survival=.10), query_panel=query_lock(),
                scalar_diagnostics=["real_win", [1, 1, 2]], ips_roots="first supported root per world and menu kind",
                independent_real_growth=False,
                real_growth_reason="Protect natural coverage, full paired native proofs and sealed OV64 confirmation")
    for role, n in sizes.items():
        save(OUT / f"plan-{role}.json", [assignment(role, i) for i in range(n)])
    save(OUT / "production-freeze.json", spec)
    print(spec, flush=True)


def training_sources():
    spec = read(OUT / "production-freeze.json")
    lanes = spec["lanes"]
    domains = ["dev", "train"]
    plans = {k: read(OUT / f"plan-{k}.json") for k in domains}
    specs = plans["dev"] + plans["train"]
    work = [(lane, lanes, specs, False) for lane in range(lanes)]
    started = perf_counter()
    with ProcessPoolExecutor(max_workers=lanes) as pool:
        list(pool.map(run_lane, work))
    for domain, plan in plans.items():
        summary = census(plan, True)
        summary.update(joint_wall_s=perf_counter()-started, lanes=lanes)
        save(OUT / f"production-{domain}.json", summary)
        print(domain, {k: v for k, v in summary.items() if k != "pins"}, flush=True)


if __name__ == "__main__":
    cli = ArgumentParser()
    cli.add_argument("role", choices=["pilot", "freeze", "training_sources", *DOMAINS])
    cli.add_argument("count", type=int, nargs="?")
    cli.add_argument("lanes", type=int, nargs="?")
    args = cli.parse_args()
    if args.role == "freeze":
        freeze()
    elif args.role == "training_sources":
        training_sources()
    else:
        launch(args.role, args.count, args.lanes)
