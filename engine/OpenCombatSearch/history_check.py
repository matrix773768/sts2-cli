"""Rank the frozen historical menus and inspect per-enemy player attention at realized C."""

from runner import *
from encode import Inventory


@torch.inference_mode()
def attention(model, board, deck):
    inv = Inventory()
    row = panel.raw_features(inv, board, deck)
    t = torch.tensor(inv.table, dtype=torch.float32)
    ids = torch.tensor([row])
    r = t[ids]
    g = r[:, :, 0].long()
    groups = int(g.max()) + 1
    x = model.encode(torch.cat((model.ids(r[:, :, 1:4].long()).flatten(-2), r[:, :, 4:]), -1))

    def pool(z):
        return z.new_zeros((1, groups, z.size(-1))).scatter_add_(1, g.unsqueeze(-1).expand_as(z), z)

    group = pool(x) / 5
    local = torch.cat((x, group.gather(1, g.unsqueeze(-1).expand_as(x))), -1)
    p = model.player(local)
    e = pool(model.enemy(local))[:, 1:] / 2
    q = model.query(torch.cat((e, e.sum(1, keepdim=True).expand_as(e) / 3), -1))
    alpha = (
        (torch.bmm(q, model.key(p).transpose(1, 2)) * 0.25)
        .masked_fill((g != 0)[:, None, :], -1e9)
        .softmax(-1)[0]
    )
    labels = ["player"]
    for z in ("deck", "hand", "play", "discard", "exhaust", "top", "bottom", "bag"):
        cs = deck if z == "deck" else board[z]
        if z == "bag":
            cs = [c for c, n in cs for _ in range(n)]
        labels.extend(f"{z}/{c['kind']}" for c in cs)
    for z in ("powers", "relics"):
        labels.extend(f"{z}/{k}" for k, n in board[z])
    labels.extend("potion/" + p for p in board["potions"])
    assert len(labels) == int((g == 0).sum())
    by = []
    for ai, enemy in zip(alpha, board["enemies"]):
        if enemy["hp"] <= 0:
            continue
        weights = ai[: len(labels)].tolist()
        by.append(
            dict(
                enemy=enemy["kind"],
                hp=enemy["hp"],
                top=sorted(zip(labels, weights), key=lambda kv: -kv[1])[:4],
                weights=weights,
            )
        )
    tv = max(
        (sum(abs(a - b) for a, b in zip(x["weights"], y["weights"])) / 2 for x in by for y in by),
        default=0,
    )
    return dict(entities=labels, readers=by, max_tv=tv)


def main():
    source = assets.resolve("experiment-logs/rep12a-v1/case-menus.json.gz")
    ms = read(source)
    before = Score()
    after = Score(True)
    hist = read(REPO / "experiments/m1-rep-10a1/fights/07.json")
    root = next(
        x for x in read(REPO / "experiments/m1-rep-10a1/fight-entries.json") if x["floor"] == 7
    )
    data = {}
    for turn in (1, 4, 5):
        group = [m for m in ms if m["turn"] == turn]
        first = group[0]
        j = dict(
            full(4015134112),
            task="C",
            pct=0,
            act=1,
            floor=7,
            enc=root["enc"],
            room=root["room"],
            boss=0,
            prefix=first["prefix"],
            one_step=True,
        )
        generations = {}
        for name, open_ in [("original", False), ("open", True)]:
            rr = native.simulate(
                [dict(j, open=open_, search=True)], None, exe=EXE, extra=lambda q: 0
            )[0]
            m = rr["search_log"][0]
            paths = [tuple(o["actions"]) for o in m["options"]]
            ends = [o["end"] for o in m["options"]]
            generations[name] = dict(
                count=m["count"],
                reference=m["has_reference"],
                stats=m["stats"],
                paths=paths,
                exact_historical_paths=sum(tuple(h["physical"]) in paths for h in group),
                historical_boards=sum(h["board"] in ends for h in group),
                prefixes=m.get("prefixes", []),
            )
        ends = [h["board"] for h in group]
        ws = [sc.values(ends, first["deck"]) for sc in (before, after)]
        table = []
        for i, h in enumerate(group):
            table.append(
                dict(
                    id=i,
                    plan=h["plan"],
                    hp=h["terminal_hp"],
                    old=ws[0][i],
                    new=ws[1][i],
                    old_rank=1 + sum(x > ws[0][i] for x in ws[0]),
                    new_rank=1 + sum(x > ws[1][i] for x in ws[1]),
                    attention=attention(after.model, h["board"], h["deck"]),
                )
            )
        data[turn] = dict(generation=generations, rows=table)
    write(LOG / "history-full.json.gz", data)
    short = {
        t: dict(
            generation={
                k: {n: v for n, v in x.items() if n not in ("paths", "prefixes")}
                for k, x in s["generation"].items()
            },
            rows=[
                {k: v for k, v in row.items() if k != "attention"}
                | {"reader_tv": row["attention"]["max_tv"]}
                for row in s["rows"]
            ],
        )
        for t, s in data.items()
    }
    write(OUT / "history.json", short)


if __name__ == "__main__":
    main()
