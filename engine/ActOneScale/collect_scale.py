"""Run disjoint shard ranges through the frozen REP-11A native binaries."""
import argparse
import concurrent.futures as ft
import time
from scale import CONF, DATA, DEADLINE, START, bind_collector, native

def run(kind, first, count, workers, shard):
    bind_collector()
    models = None
    if kind in ("confirm","milestone"):
        from train_scale import live_models
        models = live_models(milestone=kind == "milestone")
        if kind == "milestone":
            assert 4150000000 <= first < first + count <= 4150001024
            native.split = lambda _: "milestone-development"
    elif kind == "natural":
        assert START <= first < first + count <= START + 49152
    if kind == "confirm":
        assert CONF <= first < first + count <= CONF + 8192
    with ft.ThreadPoolExecutor(workers) as pool:
        active = {}
        todo = iter(range(first, first + count, shard))
        while True:
            while len(active) < workers and time.time() < DEADLINE - 90:
                s = next(todo, None)
                if s is None:
                    break
                if (DATA / kind / f"{s}.json.gz").exists():
                    continue
                f = pool.submit(native.produce, kind, s, min(shard, first + count - s), models, 16384 + 22464)
                active[f] = s
            if not active:
                break
            done, _ = ft.wait(active, return_when=ft.FIRST_COMPLETED)
            for f in done:
                s = active.pop(f)
                f.result()
                print(kind, s, time.time(), flush=True)

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("kind", choices=["natural", "confirm", "milestone"])
    for arg in ("first", "count", "workers", "shard"):
        p.add_argument(arg, type=int)
    args = p.parse_args()
    run(**vars(args))
