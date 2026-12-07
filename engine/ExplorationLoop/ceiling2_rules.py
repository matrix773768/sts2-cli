"""Isolated retest of the five incomplete CEILING-1 roots."""
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from time import perf_counter, time_ns

from ceiling01_capture import dependencies
from ceiling02_pair import verify_entry
from ceiling02_paths import CEILING1_OUT, OUT, RAW, checked, read, save

CASES = {
    "8dbae73c55": "Nostalgia generated-card identity",
    "4bd452c040": "Dual Wield actual selection boundary",
    "dbfba98726": "Ashwater confirmation at exhausted hand cap",
    "91313cdce2": "Fossil Stalker Strength and intent",
    "bbb59de999": "Membership Card live merchant pricing",
}


def main():
    dependencies()
    ref = read(CEILING1_OUT / "panel.json")["entries"]
    entries = [r for r in read(checked(ref)[0]) if r["id"][:10] in CASES]
    assert len(entries) == len(CASES)
    batch = RAW / "historical-witnesses" / str(time_ns())
    batch.mkdir(parents=True)
    start = perf_counter()
    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(partial(verify_entry, batch=batch), entries))
    save(OUT / f"historical-{batch.name}.json", {"source": ref, "wall_s": perf_counter()-start,
          "cases": CASES, "results": rows})


if __name__ == "__main__":
    main()
