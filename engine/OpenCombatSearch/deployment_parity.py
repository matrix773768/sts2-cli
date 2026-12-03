"""Certify shipped default-open and explicit legacy on every formal trajectory and menu."""

from runner import *
from search_accept import essentials


def main():
    torch.set_num_threads(1)
    base = roots("replacement", 256)
    summary = {}
    for arm in "ABCDE":
        model = Score(arm in "DE") if arm != "A" else None

        def one(p):
            i = int(p.name.split(".")[0])
            expected = read(p)
            result = run(base[i * 4 : i * 4 + 4], arm, model, deployment=True)
            assert essentials(expected) == essentials(result)
            totals = collections.Counter(fights=len(result["rows"]))
            for x, y in zip(expected["rows"], result["rows"]):
                assert (
                    x["win"] == y["win"]
                    and x["potions"] == y["potions"]
                    and x["C_steps"] == y["C_steps"]
                )
                for a, b in zip(x["menus"], y["menus"]):
                    assert {
                        k: v for k, v in a.items() if k not in ("inference_ns", "generation_ns")
                    } == {k: v for k, v in b.items() if k not in ("inference_ns", "generation_ns")}
                    totals.update(menus=1, options=a["count"])
            return totals

        total = collections.Counter()
        with concurrent.futures.ThreadPoolExecutor(6) as pool:
            for t in pool.map(one, sorted((LOG / "formal-2" / arm).glob("*.gz"))):
                total.update(t)
        summary[arm] = dict(total)
        print(arm, dict(total), flush=True)
    binary = assets.resolve("engine-builds/rep12a1-default-v1/target/release/rep12a1_default.exe")
    write(
        OUT / "deployment-parity.json",
        dict(
            binary=assets.entry(binary),
            reference=assets.entry(EXE),
            explicit_legacy="BD",
            open_field_omitted="CE",
            matched=summary,
        ),
    )


if __name__ == "__main__":
    main()
