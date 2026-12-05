"""New naturally reached entrances under the same frozen 12J production policy."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import threading
import time

from prod_paths import FRESH, PINS, RAW, ROOMS, checked, cutoff, pin, read, split, write

WAVE = 256
BLOCK = 8


class SourceSupply:
    def __init__(self, workers):
        import pipeline
        from pipeline import p
        pipeline.RAW = p.native.LOG = p.wire.LOG = RAW
        self.p = p
        self.teacher = checked(PINS["greedy"])
        for k in ("combat", "card_rewards", "outside", "outside_metadata"):
            checked(PINS[k])
        self.local = threading.local()
        self.workers = workers

    def block(self, start):
        path = RAW / "sources" / f"{start}.json.gz"
        seeds = list(range(start, start + BLOCK))
        if not path.exists():
            if not hasattr(self.local, "outside"):
                self.local.outside = self.p.native.scorer()
            t = time.perf_counter_ns()
            worlds = self.p.sim([self.p.full(x, infer=True, extended=True) for x in seeds],
                                self.teacher, self.local.outside)
            comp = [self.p.native.compact(w) for w in worlds]
            simulated = time.perf_counter_ns()
            proof = self.p.tape_audit.verify(comp, self.p.AUDIT)
            write(path, dict(worlds=comp, proof=proof, rollout_ns=simulated-t,
                             audit_ns=time.perf_counter_ns()-simulated), sync=True)
        data = read(path)
        assert [w["world"] for w in data["worlds"]] == [w["world"] for w in data["proof"]] == seeds
        ref = pin(path)
        rows = []
        counts = Counter()
        statuses = Counter()
        for wi, world in enumerate(data["worlds"]):
            statuses[world["status"]] += 1
            for fi, fight in enumerate(world["settled"]):
                room = fight["room"]
                counts[room] += 1
                if room in ROOMS:
                    entries = dict(seed=world["world"], offset=fight["entry_step"], room=room,
                                   source_ref=ref, world_index=wi, fight_index=fi, split=split(world["world"]))
                    rows.append(entries)
        return ref, rows, dict(counts), dict(statuses), data["rollout_ns"], data["audit_ns"]

    def wave(self, start):
        assert FRESH[0] <= start <= sum(FRESH)-WAVE and (start-FRESH[0]) % WAVE == 0
        if time.time() + 50 >= cutoff():
            return None
        t = time.perf_counter()
        with ThreadPoolExecutor(self.workers) as pool:
            items = list(pool.map(self.block, range(start, start+WAVE, BLOCK)))
        references = [r[0] for r in items]
        data = dict(start=start, worlds=WAVE, sources=references, counts=dict(sum((Counter(r[2]) for r in items), Counter())),
                    statuses=dict(sum((Counter(r[3]) for r in items), Counter())),
                    production_s=time.perf_counter()-t, worker_rollout_ns=sum(r[4] for r in items),
                    worker_audit_ns=sum(r[5] for r in items))
        return [e for r in items for e in r[1]], data
