"""Measure the actual feature masks, including live enemies whose C intent is public."""

from runner import *
from encode import simple_draw, card_table


def measure(files, limit):
    counts = collections.Counter()
    strata = collections.defaultdict(collections.Counter)
    for path in files:
        for w in read(path):
            cards = card_table(w["cards"])
            for f in w["settled"]:
                counts["fights"] += 1
                for s, b in f["cs"]:
                    out = collections.Counter(C=1)
                    if simple_draw(b, f["deck"], cards):
                        out["explicit_draw_probability"] = 1
                    if b["top"]:
                        out["with_public_top"] = 1
                    if b["bottom"]:
                        out["with_public_bottom"] = 1
                    living = [e for e in b["enemies"] if e["hp"] > 0]
                    out["living_enemies"] += len(living)
                    out["intent_or_visible"] += sum(
                        bool(e["intent"] or e["visible_intents"]) for e in living
                    )
                    out["visible_intent_list"] += sum(bool(e["visible_intents"]) for e in living)
                    out["attack_damage_hits"] += sum(e["attack"] is not None for e in living)
                    out["history_kind"] += sum(e["previous_intent"] is not None for e in living)
                    out["all_living_have_intent"] += bool(living) and all(
                        e["intent"] or e["visible_intents"] for e in living
                    )
                    counts.update(out)
                    strata[f["room"]].update(out)
                if counts["fights"] == limit:
                    return dict(counts=counts, room=dict(strata))
    return dict(counts=counts, room=dict(strata))


if __name__ == "__main__":
    source = assets.resolve("trajectories/rep12a-v1")
    res = {
        k: measure(sorted((source / k).glob("*.gz")), n)
        for k, n in [("train", 262144), ("dev", 100000)]
    }
    assert res["train"]["counts"]["C"] == 862588
    write(OUT / "feature-coverage.json", res)
