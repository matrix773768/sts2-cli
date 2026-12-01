"""Use the frozen night runner and the original exposure plan for paired timings."""
import argparse
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "TacticalLearning"))
import run
from auxiliary import SearchLoss, cache_inputs


def benchmark(name, updates, optimized):
    if optimized:
        run.JoinedLoss = SearchLoss
        original = run.update

        def cached(h, *args, candidate_loss, **kwargs):
            if not hasattr(candidate_loss.bank, "direct_inputs"):
                cache_inputs(h, candidate_loss.bank)
            return original(h, *args, candidate_loss=candidate_loss, **kwargs)
        run.update = cached
    run.run(SimpleNamespace(name=name, updates=updates, expanded=True, final_bank=True, paced=True,
                            seconds=28800, pace_horizon=None, milestones=[37,38,39], dev_every=64,
                            source=None, resume=False, index="recommended.json"))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("name")
    p.add_argument("--updates", type=int, default=4)
    p.add_argument("--optimized", action="store_true")
    a = p.parse_args()
    benchmark(a.name, a.updates, a.optimized)
