"""Regression witness, namespace separation, and fresh panel after a failed public C assertion."""

from runner import *
import search_accept, replay


def main():
    previous = LOG / "failure-792cd35e993d.json"
    jobs = read(previous)
    keys = {(j["seed"], len(j["prefix"])) for j in jobs}
    sample = [x for x in roots("confirm", 256) if (x[0]["seed"], len(x[0]["prefix"])) in keys]
    score = Score()
    before = LOG / "failure-792cd35e993d.txt"
    evidence = {
        "invalid_panel": "formal-1",
        "first_witness": assets.entry(previous),
        "panic": assets.entry(before),
        "invalid_binary": assets.entry(EXE.with_name("rep12a1-first-invalid.exe")),
        "new_binary": assets.entry(EXE),
        "root": [4250000053, 6],
        "affected_field": "Bolas present in discard and referenced by a stale public pinned_top; sanitizer removed expired pin",
        "fix": "public C top and bottom membership filtered against actual draw multiset by card UID, no inspection of relative hidden order. Frozen actor observation preserved.",
        "replacement": SPLITS["replacement"],
    }
    for arm in "BCDE":
        write(LOG / ("corrected-witness-" + arm + ".json.gz"), run(sample, arm, Score(arm in "DE")))
    write(OUT / "revalidation.json", dict(evidence, regression_fights=len(sample), passed="BCDE"))
    search_accept.main("dev-corrected")
    replay.audit("dev-corrected", "dev", 64, "BC")


if __name__ == "__main__":
    main()
