"""Use the already accepted CPU menu scorer and separate native proofs."""
from collections import Counter
import threading
from time import perf_counter

from search_study import ASSET, FAST, LEARN, OUT, PINS, RAW, REPO, open_pin, pin, pinned, read, sha
import pipeline
from pipeline import Lane, Native, digest, p

pipeline.RAW = p.native.LOG = p.wire.LOG = RAW
p.torch.set_num_threads(1)

JB_SHA = "04d529d7d4b78f021fae1d56ef5afc089a36ea9701e454edd0ebd4cab49c4d02"
PANELS = ("Hard", "Natural")


def specs():
    return {
        "Hard": ("panel.json", ("Elite", "Boss")),
        "Natural": ("natural-panel.json", ("Natural",)),
    }


def identity():
    from search_study import HARD
    all_ = {}
    for panel, (filename, _) in specs().items():
        history = LEARN / f"dev-{panel}-J-B-2048-O96.json"
        info = read(history)
        assert info["identity"]["panel"] == sha(HARD / filename)
        assert info["identity"]["weight"]["sha256"] == JB_SHA and info["identity"]["budget"] == "O96"
        all_[panel] = dict(entrances=sha(HARD / filename), archive=sha(history), settled_refs=info["files"])
    base = read(FAST / "build-compact.json")["O64"]
    proof = read(REPO / "experiments/m1-rep-12g/build.json")["executable"]
    return dict(panels=all_, weight=info["identity"]["weight"], engine=dict(path=base["binary"], sha256=base["sha256"]),
                actor=PINS["combat"], independent_conditional=proof, independent_physical=PINS["greedy"])


class Runtimes:
    def __init__(self):
        self.identity = identity()
        self.local = threading.local()
        self.workers = []
        self.model = p.torch.load(pinned(self.identity["weight"]), map_location="cpu", weights_only=False)["model"]
        pinned(self.identity["actor"])
        self.reference = open_pin(self.identity["engine"])
        self.conditional_proof = open_pin(self.identity["independent_conditional"])
        self.physical_proof = pinned(self.identity["independent_physical"])
        self.research = open_pin(read(OUT / "build.json")["binary"])

    def run(self, job, *, engine="research", deck=None):
        lane = getattr(self.local, "lane", None)
        if lane is None:
            lane = self.local.lane = Lane("O96", "compact")
            self.local.processes = {}
            lane.sc.model.load_state_dict(self.model)
        if engine not in self.local.processes:
            native = Native(getattr(self, engine), True)
            self.local.processes[engine] = native
            self.workers.append(native)
        worker = self.local.processes[engine]
        lane.clock = Counter()
        t = perf_counter()
        w, menu, _ = worker.run(dict(job, open=True, search=True, transition_limit=96) | job,
                                lane.score, lane.outer, lane.clock)
        elapsed = perf_counter()-t
        values = iter(menu)
        for item in w["search_log"]:
            if "chosen" in item or "score_only" in item:
                choices, answer, scores = next(values)
                assert item["options"] == choices and item.get("chosen", item.get("score_only")) == answer
                item["scores"] = scores
            elif deck is not None and item["count"] == 1:
                item["diagnostic_scores"] = lane.score(dict(c_menu=item["options"], deck=deck))[1]
        assert next(values, None) is None
        return w, menu, dict(lane.clock, play_s=elapsed)

    def verify_conditional(self, jobs):
        return p.sim(jobs, self.conditional_proof)

    def verify_original(self, job):
        result, = p.sim([job], self.physical_proof)
        return result

    def reset(self):
        # A failed pipe belongs to this lane. Keep other jobs and completed shards.
        for worker in getattr(self.local, "processes", {}).values():
            try:
                worker.close()
            finally:
                self.workers.remove(worker)
        self.local.processes = {}

    def close(self):
        for worker in self.workers:
            worker.close()


def strip_menu(m):
    return {k: m[k] for k in ("step", "turn", "legal", "deck_size", "count", "has_reference",
                             "options", "chosen", "score_only", "scores") if k in m}


def parity(new, old):
    assert strip_menu(new) == strip_menu(old), "candidate/deployment parity"
    assert all(new["stats"][k] == v for k, v in old["stats"].items()), "frozen counters"
    for a, b in zip(new["prefixes"], old["prefixes"], strict=True):
        assert all(a[k] == v for k, v in b.items()), "frozen random prefixes"


def physical_id(job):
    return f"{job['seed']}:{len(job['prefix'])}"
