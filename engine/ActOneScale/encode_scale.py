"""Extend the REP-11A reservoir and graph cache using the original encoder."""
import concurrent.futures as ft
import time
from scale import CACHE, DATA, DEADLINE
import cache

def encode(path):
    cache.CACHE = CACHE
    cache.encode(path)

if __name__ == "__main__":
    with ft.ProcessPoolExecutor(3) as pool:
        while time.time() < DEADLINE - 90:
            pending = [p for p in sorted((DATA / "natural").glob("*.gz"))
                       if not (CACHE / (p.stem + ".pkl")).exists()]
            for _ in pool.map(encode, pending, chunksize=3):
                pass
            count = len(list(CACHE.glob("*.pkl")))
            print(count, flush=True)
            if count == 3072:
                break
            time.sleep(5)
