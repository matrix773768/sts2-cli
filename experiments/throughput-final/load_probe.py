"""Run the production scheduler on a small paired workload, isolated to this module."""
import os
import sys

from common import HERE

sys.path.insert(0, str(HERE.with_name("throughput-1.1")))
import campaign

# Spawned lane processes import this module as __mp_main__ as well. The
# collector's input switch is local to these processes and this diagnostic.
class GreedyDiagnostic(campaign.Standard):
    def begin_exchange(self, *args, **kwargs):
        parent = super().begin_exchange(*args, **kwargs)
        request, score, extra, clocks = next(parent)
        world = yield dict(request, search=False), score, extra, clocks
        try:
            parent.send(world)
        except StopIteration as result:
            return result.value
        raise RuntimeError("unexpected second native exchange")

    def prove_battle(self, seed, query, arm, world, data):
        assert not world["search_log"] and not data["c_receipts"] and not data["b_receipts"]
        proof = super().prove_battle(seed, query, arm, world, data)
        proof["arm"] = "diagnostic-actor"
        return proof


class ShortSearchDiagnostic(campaign.Standard):
    def begin_exchange(self, job, arm, *, trace=False, budget=96):
        # B0 retains the frozen room-routed JB / B40 reads, without B/C offers.
        route = arm if os.environ["TP_FINAL_LOAD"]=="o8-bc" else "B0"
        return super().begin_exchange(job, route, trace=trace, budget=8)

    def prove_battle(self, seed, query, arm, world, data):
        identity = os.environ["TP_FINAL_LOAD"]
        assert all(q["stats"]["steps"]<=8 for q in world["search_log"])
        if identity=="o8":
            assert not data["b_receipts"] and not data["c_receipts"]
        proof = super().prove_battle(seed, query, arm, world, data)
        proof["arm"] = "diagnostic-"+identity
        return proof


if os.environ.get("TP_FINAL_LOAD") == "actor":
    campaign.Standard = GreedyDiagnostic
elif os.environ.get("TP_FINAL_LOAD") in ("o8", "o8-bc"):
    campaign.Standard = ShortSearchDiagnostic

if __name__ == "__main__":
    campaign.main()
