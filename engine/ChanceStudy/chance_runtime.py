"""Public scoring, physically sampled first-C rollouts, and independent tape verification."""
from collections import Counter
from math import isfinite
import os
import shutil
import subprocess
import tempfile
from time import perf_counter

from chance_paths import OUT, RAW, REPO, open_pin, read
from runtime_audit import Runtimes, digest, parity
import pipeline
from pipeline import Lane, Native, p

POLICIES = {"P-A": 0, "P-S": 32, "P-H": 96}
TERMINAL = {"BattleVictory", "Boss1Clear", "Death"}


def configure():
    RAW.mkdir(parents=True, exist_ok=True)
    pipeline.RAW = p.native.LOG = p.wire.LOG = RAW
    p.torch.set_num_threads(1)


class Proof(Native):
    """REP-12G's independent collect protocol, reused without any policy callback."""

    def check(self, jobs):
        if not jobs:
            return []
        if self.proc is None:
            self.proc = subprocess.Popen(
                [self.exe, "worker", REPO / "experiments", self.work], cwd=REPO,
                env=dict(os.environ, REP6B_OUTSIDE=str(p.native.OUTSIDE)),
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.err,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        (self.work / "jobs.json").write_bytes(p.orjson.dumps(jobs))
        self.proc.stdin.write(b"run\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if line.strip() != b"done":
            self.err.flush()
            raise RuntimeError((self.work / "stderr").read_text(errors="replace")[-3000:])
        return p.orjson.loads((self.work / "episodes.json").read_bytes())


class Runtime(Runtimes):
    def __init__(self, *, short=True, b40=False):
        configure()
        super().__init__()
        self.proof = None
        if short:
            build = read(OUT / "build.json")
            self.research = open_pin(build["research"]["binary"])
            self.proof = Proof(open_pin(build["proof"]["binary"]), False)
            self.workers.append(self.proof)
        self.b40 = None
        if b40:
            path = REPO / "experiments/m1-rep-17-capacity-1e/first/act1-route-policy.json"
            self.b40_pin = read(path)["hard"]
            state = p.torch.load(open_pin(self.b40_pin), map_location="cpu", weights_only=True)
            assert state["identity"]["arm"] == "B40" and state["identity"]["updates"] == 98304
            self.b40 = Lane("O96", "compact")
            self.b40.sc.model.load_state_dict(state["weights"], strict=True)

    def fixed_menu(self, root):
        q = dict(root["job"], one_step=True, audit_root=False, audit_root_public=True)
        frozen, _, _ = self.run(q, engine="reference")
        actual, _, wall = self.run(dict(q, audit_capture=True))
        menu, = actual["search_log"]
        parity(menu, frozen["search_log"][0])
        assert actual["hash"] == frozen["hash"]
        if root.get("census"):
            assert digest(menu["options"]) == root["census"]["menu_digest"]
            assert digest(menu.get("scores")) == root["census"]["score_digest"]
        assert len(menu["options"]) == menu["count"]
        if root.get("tape") and "chosen" not in menu:
            assert root["tape"][0] == menu["actor"]
        public = actual["audit_root_public"]
        return public, menu, wall

    def score_endpoint(self, endpoint, deck, use_b40=False):
        lane = self.b40 if use_b40 else self.local.lane
        if use_b40:
            lane.clock = Counter()
        _, values = lane.score({"c_menu": [{"end": endpoint}], "deck": deck})
        value, = values
        if not isfinite(value):
            raise ValueError("nonfinite C score")
        return value

    def rollout(self, root, row, key, public, policy, *, short=True, witness=False, perturb=None,
                score_b40=False):
        budget = POLICIES[policy]
        q = {**root["job"], "task": "C", "eval": True, "open": True,
             "audit_snapshot": 0, "audit_root": False, "paired_sample": key, "audit_force": row["path"],
             "audit_log": witness, "search": budget > 0, "transition_limit": budget or 32,
             "chance_first_c": short, "chance_events": witness, "detail": witness,
             "audit_root_public": witness}
        if perturb == "order" or perturb == "rng":
            q["chance_perturb"] = perturb
        elif perturb is not None:
            q["paired_scramble_first"] = perturb
        world, _, clocks = self.run(q)
        result = dict(candidate=row["id"], key=key, policy=policy, status=world["status"],
                      physical=world["steps"], search=sum(m["stats"]["steps"] for m in world["search_log"]),
                      wall_s=clocks["play_s"], restore_us=world["restore_us"],
                      c_wall_ns=clocks.get("c_forward_ns", 0) + clocks.get("c_encode_pack_other_ns", 0))
        if witness:
            assert world["audit_root_public"] == public
            result["witness"] = dict(public=world["audit_root_public"], menus=world["search_log"],
                                     inputs=world["rows"], events=world.get("chance_events"))
        if len(world["settled"]) == 1 and world["status"] in TERMINAL:
            fight, = world["settled"]
            actions = fight["actions"]
            result["terminal"] = {k: fight[k] for k in ("hp", "win", "entry", "potions", "after")}
            result["cs"] = fight["cs"] if witness else None
            if fight["cs"]:
                step, board = fight["cs"][0]
                result["first_c"] = dict(step=step, board=board)
            result["hp"] = fight["hp"]
            if short:
                if fight["cs"]:
                    result["failure"] = "physical terminal crossed C"
                result["quote"] = fight["hp"]
                if score_b40:
                    result["b40"] = fight["hp"]
        elif short and world["status"] == "FirstC":
            actions = world["chance_actions"]
            result["first_c"] = world["chance_endpoint"]
            start = perf_counter()
            result["quote"] = self.score_endpoint(result["first_c"]["board"], public["deck"])
            if score_b40:
                result["b40"] = self.score_endpoint(result["first_c"]["board"], public["deck"], True)
            result["endpoint_score_s"] = perf_counter() - start
        else:
            result["failure"] = world["status"]
            result["actions"] = world.get("chance_actions", [])
            return result, None
        result["actions"] = actions
        played = [a[1] for a in actions]
        if played[:len(row["path"])] != row["path"] or len(played) != result["physical"]:
            result["failure"] = "physical candidate binding mismatch"
        if result.get("first_c") and short and result["first_c"]["step"] != len(played) - 1:
            result["failure"] = "physical stop beyond first C"
        if len(played) > len(row["path"]) and budget and world["search_log"][0]["step"] != len(row["path"]):
            result["failure"] = "missing fresh post-prefix search"
        if row.get("end") is not None:
            expected = row["end"]
            if expected.get("terminal"):
                if len(played) != len(row["path"]) or result.get("hp") != expected["hp"]:
                    result["failure"] = "deterministic terminal mismatch"
            elif result.get("first_c") != {"step": len(row["path"]) - 1, "board": expected}:
                result["failure"] = "deterministic first C mismatch"
        proof = dict(root["job"], search=False, open=True, audit_root=False, paired_sample=key, paired_audit=played,
                     chance_first_c=short) if "failure" not in result else None
        return result, proof

    def verify(self, buffer):
        start = perf_counter()
        pending = [(row, job) for row, job in buffer if job is not None]
        submissions = [job for _, job in pending]
        receipts = self.proof.check(submissions)
        for (row, job), proof in zip(pending, receipts, strict=True):
            actions = [a[2] for a in row["actions"]]
            if row["status"] == "FirstC":
                correct = proof["status"] == "verified_first_c" and proof["actions"] == actions
                correct = correct and all(proof[k] == row["first_c"][k] for k in ("step", "board"))
            else:
                correct = proof["status"] == "verified" and proof["actions"] == actions
                correct = correct and all(proof[k] == v for k, v in row["terminal"].items())
                cs = proof.get("cs", [])
                correct = correct and row.get("first_c") == (
                    dict(step=cs[0][0], board=cs[0][1]) if cs else None)
                if row["cs"] is not None:
                    correct = correct and cs == row["cs"]
            row["verified"] = correct
            row["proof"] = dict(status=proof["status"], sha256=digest(proof))
            if not correct:
                row.update(failure="independent native replay mismatch", rejected_proof=proof)
        return perf_counter() - start
