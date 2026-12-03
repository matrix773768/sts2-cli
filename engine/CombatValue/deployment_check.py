"""Check that deployment scores the same public board as training, including draw marginals."""

from panel import *
from encode import simple_draw


def main():
    scorer_ = Scorer(262144)
    tested = 0
    known = 0
    delta = 0.0
    for path in sorted((ROOT / "dev").glob("*.gz"))[:4]:
        for w in orjson.loads(gzip.decompress(path.read_bytes())):
            card_defs = w["cards"]
            cards = card_table(card_defs)
            for f in w["settled"]:
                if not f["cs"]:
                    continue
                _, b = f["cs"][0]
                inv = Inventory()
                row = inv.board(b, f["deck"], cards)
                table = torch.tensor(inv.table, dtype=torch.float32)
                with torch.no_grad():
                    pred = scorer_.model(
                        table, torch.tensor([row]), int(table[:, 0].max()) + 1
                    ).item()
                native = dict(b)
                for z in ("hand", "discard", "exhaust", "play", "top", "bottom"):
                    native[z] = [card_defs[i] for i in b[z]]
                native["bag"] = [(card_defs[i], n) for i, n in reversed(b["bag"])]
                native["map"] = "audit-only"
                native["rng"] = "audit-only"
                ws = scorer_.values([native], [card_defs[i] for i in f["deck"]])
                delta = max(delta, abs(ws[0] - (b["hp"] - pred)))
                if simple_draw(b, f["deck"], cards):
                    # 4 identity columns plus six card mechanics put the per-instance probability at index 10.
                    first = 1 + len(f["deck"])
                    last = (
                        first
                        + sum(
                            len(b[z])
                            for z in ("hand", "discard", "exhaust", "play", "top", "bottom")
                        )
                        + sum(n for _, n in b["bag"])
                    )
                    assert abs(sum(inv.table[i][10] for i in row[first:last]) - 5) < 1e-5
                    known += 1
                tested += 1
    assert known > 0 and delta < 0.001
    value.save(
        OUT / "deployment-equivalence.json",
        dict(
            sampled_development_boards=tested,
            exact_marginal_mass_cases=known,
            max_abs_hp_difference=delta,
            tolerance=0.001,
        ),
    )


if __name__ == "__main__":
    main()
