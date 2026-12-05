"""Independent native verification and one physical-root producer lane."""
from collections import Counter
from functools import lru_cache
import time

from prod_paths import ASSET, POLICY, PINS, RAW, checked, read
from selection import choose


@lru_cache(maxsize=40)
def asset(path, sha256):
    return read(checked(dict(path=path, sha256=sha256)))


def asset_data(ref):
    return asset(ref["path"], ref["sha256"])


def side_effect_count(steps):
    return sum(a[2].startswith("DrinkPotion ") for a in steps)


class Collector:
    def __init__(self, binary):
        import pipeline
        from pipeline import Lane, Native, digest, p
        pipeline.RAW = p.native.LOG = p.wire.LOG = RAW
        self.native = Native(binary, True)
        self.lane = Lane("O96", "compact")
        self.p, self.digest = p, digest
        self.proof = ASSET / PINS["greedy"]["path"]
        self.clock = Counter()

    def close(self):
        self.native.close()

    def job(self, seed, fight, world):
        return self.p.full(seed, task="C", prefix=world["tape"][:fight["entry_step"]],
                           floor=fight["floor"], act=1, enc=fight["enc"], room=fight["room"],
                           boss=fight["boss"], pct=0, measure_prefix=True)

    def materialize(self, spec):
        t = time.perf_counter_ns()
        source = asset_data(spec["source_ref"])
        world = source["worlds"][spec["world_index"]]
        fight = world["settled"][spec["fight_index"]]
        entry = dict(job=self.job(spec["seed"], fight, world), seed=spec["seed"], split=spec["split"],
                     offset=spec["offset"], room=spec["room"], enc=fight["enc"],
                     source=spec["source_ref"], source_world=spec["world_index"],
                     source_fight=spec["fight_index"], hp=fight["entry"], before=fight["before"],
                     deck=[world["cards"][k] for k in fight["deck"]])
        assert entry["seed"] == world["world"] and spec["room"] == fight["room"]
        assert entry["offset"] == fight["entry_step"] == len(entry["job"]["prefix"])
        archived = None
        if "legacy_ref" in spec:
            data = asset_data(spec["legacy_ref"])
            archived = data["records"][spec["natural_row"]]
            assert data["identity"]["budget"] == "O96" and data["identity"]["teacher"] == "old C"
            assert (archived["seed"], archived["offset"], archived["room"], archived["enc"]) == (
                entry["seed"], entry["offset"], entry["room"], entry["enc"])
            assert archived["verified"] and archived["deck"] == entry["deck"]
            entry["legacy"] = dict(shard=spec["legacy_ref"], row=spec["natural_row"])
        self.clock["entry_materialize_ns"] += time.perf_counter_ns() - t
        return entry, archived

    def run(self, job, kind):
        self.lane.clock = Counter()
        start = time.perf_counter_ns()
        world, menus, _ = self.native.run(dict(job, open=True, search=True, transition_limit=96,
                                               one_step=False, detail=False),
                                           self.lane.score, self.lane.outer, self.lane.clock)
        self.clock[f"{kind}_wall_ns"] += time.perf_counter_ns() - start
        for k, v in self.lane.clock.items():
            self.clock[f"{kind}/{k}"] += v
        self.clock[f"{kind}_restore_us"] += world["temp2a"]["restore_us"]
        self.clock[f"{kind}_copy_ns"] += world["temp2a"]["copy_ns"] + world["temp2a"]["snapshot_ns"]
        self.clock[f"{kind}_search_ns"] += sum(m["generation_ns"] for m in world["search_log"])
        self.clock[f"{kind}_queries"] += len(world["search_log"])
        self.clock[f"{kind}_transitions"] += sum(m["stats"]["steps"] for m in world["search_log"])
        assert all(0 <= m["stats"]["steps"] <= 96 and not m["stats"].get("invalid")
                   for m in world["search_log"]), (job["seed"], world["status"])
        return world, menus

    def explore(self, spec):
        entry, old = self.materialize(spec)
        job = entry["job"]
        capture = dict(job, temp2a_capture=True, force=old["actions"] if old else [])
        world, menus = self.run(capture, "legacy_restore" if old else "natural")
        entry["menu_stats"], entry["status"] = {}, world["status"]
        if len(world["settled"]) != 1:
            entry["failure"] = "unsettled_natural"
            if old:
                raise ValueError(f"Verified legacy natural no longer settles: {job['seed']}")
            return entry, [], [], []
        f, = world["settled"]
        tape = [x[1] for x in f["actions"]]
        score_hash = self.digest([(answer, values) for _, answer, values in menus])
        assert (world["world"], f["entry"], f["before"], f["floor"], f["enc"], f["room"]) == (
            job["seed"], entry["hp"], entry["before"], job["floor"], job["enc"], job["room"])
        assert [world["cards"][i] for i in f["deck"]] == entry["deck"]
        if old:
            assert (f["actions"], f["cs"], f["hp"], f["after"], f["win"], f["potions"], score_hash) == (
                old["steps"], old["C"], old["hp"], old["after"], old["win"], old["potions"], old["scores"])
        natural_id = f"{entry['seed']}:{entry['offset']}"
        entry.update(id=natural_id, result=dict(hp=f["hp"], win=f["win"], potions=f["potions"]),
                     C_count=len(f["cs"]), action_count=len(tape), scores=score_hash)
        audits = []
        if old:
            entry["proof"] = dict(kind="12J-independent-verified", legacy=entry["legacy"])
        else:
            entry["natural"] = dict(steps=f["actions"], C=f["cs"], after=f["after"])
            audits.append((dict(job, force=tape, search=False, open=True), f, None, entry))
        ordered = iter(menus)
        logs = []
        for log in world["search_log"]:
            values = None
            if "chosen" in log or "score_only" in log:
                _, choice, values = next(ordered)
                assert choice == log.get("chosen", log.get("score_only"))
            logs.append((log, values))
        assert next(ordered, None) is None
        chosen, entry["menu_stats"] = choose(job["seed"], entry["offset"], logs, tape, self.digest)
        play = []
        pairs = []
        observed = {step: [(i, b) for i, (s, b) in enumerate(f["cs"]) if s == step]
                    for step, _ in f["cs"]}
        for group in chosen:
            step = group["step"]
            first, *alternatives = group["choices"]
            seen = observed.get(group["natural_c_step"], ())
            if len(seen) != 1 or seen[0][1] != first["C"]:
                raise ValueError(f"Deployed C not uniquely found in original battle: {natural_id}:{step}")
            gid = f"{natural_id}:{step}"
            branch_rows = []
            branch_proofs = []
            for candidate in alternatives:
                path = candidate["actions"]
                continued, _ = self.run(dict(job, temp2a_root=step, temp2a_actions=path), "branch")
                if len(continued["settled"]) != 1:
                    entry["menu_stats"]["unsettled_branch"] = entry["menu_stats"].get("unsettled_branch", 0) + 1
                    break
                g, = continued["settled"]
                actions = [a[1] for a in g["actions"]]
                expected = [[len(path)-1, candidate["C"]]]
                if actions[:len(path)] != path or [r for r in g["cs"] if r[0] < len(path)] != expected:
                    entry["menu_stats"]["branch_C_mismatch"] = entry["menu_stats"].get("branch_C_mismatch", 0) + 1
                    break
                full_potions = side_effect_count(f["actions"][:step]) + g["potions"]
                branch_id = f"{gid}:{candidate['index']}"
                branch = dict(id=branch_id, group=gid, source=natural_id, split=entry["split"],
                              steps=g["actions"], later_C=g["cs"][1:], after=g["after"],
                              hp=g["hp"], win=g["win"], potions=full_potions,
                              suffix_potions=g["potions"], status=continued["status"])
                branch_rows.append(branch)
                branch_proofs.append((dict(job, force=tape[:step]+actions, search=False, open=True),
                                      g, (step, f, expected[0][1]), branch))
                candidate.update(record=branch_id, hp=g["hp"], win=g["win"], potions=full_potions,
                                 target=candidate["C"]["hp"] - g["hp"])
            if len(branch_rows) != 3:
                continue
            first.update(record=natural_id, C_index=seen[0][0], **entry["result"],
                         target=first["C"]["hp"]-f["hp"])
            group.update(id=gid, natural=natural_id, seed=entry["seed"], offset=entry["offset"],
                         split=entry["split"], room=entry["room"], enc=entry["enc"],
                         teacher=POLICY)
            play.extend(branch_rows)
            pairs.append(group)
            audits.extend(branch_proofs)
        if not chosen:
            entry["failure"] = "no_eligible_root"
        elif not pairs:
            entry["failure"] = "no_complete_branch_group"
        return entry, pairs, play, audits

    def verify(self, audits):
        if not audits:
            return
        t = time.perf_counter_ns()
        simulated = self.p.sim([a[0] for a in audits], self.proof)
        self.clock["independent_audit_ns"] += time.perf_counter_ns() - t
        self.clock["independent_audits"] += len(audits)
        for (job, expected, context, target), world in zip(audits, simulated, strict=True):
            got, = world["settled"]
            assert [a[1] for a in got["actions"]] == job["force"]
            if context is None:
                assert got == expected, (job["seed"], job["floor"], "natural replay")
            else:
                step, base, c_start = context
                assert got["actions"][:step] == base["actions"][:step]
                assert [a[1:] for a in got["actions"][step:]] == [a[1:] for a in expected["actions"]]
                assert [r for r in got["cs"] if r[0] < step] == [r for r in base["cs"] if r[0] < step]
                assert [[s-step, b] for s,b in got["cs"] if s >= step] == expected["cs"]
                assert expected["cs"][0][1] == c_start
                assert (got["hp"],got["win"],got["potions"],got["before"],got["after"]) == (
                    expected["hp"],expected["win"],target["potions"],base["before"],expected["after"])
                assert (got["floor"], got["enc"], got["room"], got["entry"]) == (
                    base["floor"],base["enc"],base["room"],base["entry"])
            target["proof"] = dict(kind="separate-frozen-greedy-force-native", hash=world["hash"],
                                   full_tape=self.digest(got["actions"]),
                                   full_C=self.digest(got["cs"]), hp=got["hp"], win=got["win"],
                                   potions=got["potions"])

