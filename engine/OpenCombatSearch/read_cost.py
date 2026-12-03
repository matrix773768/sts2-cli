"""Single-thread CPU deployed scorer cost and per-enemy read on actual development boards."""

from runner import *
from encode import Inventory
import statistics


@torch.inference_mode()
def main():
    torch.set_num_threads(1)
    nets = [Score().model, Score(True).model]
    inv = Inventory()
    rows = []
    for p in sorted((LOG / "dev-corrected" / "C").glob("*.gz"))[:8]:
        for r in read(p)["rows"]:
            rows.extend(
                panel.raw_features(inv, b, r["deck"]) for b in r["states"] if not b.get("terminal")
            )

    def bench(fn):
        for _ in range(8):
            fn()
        chunks = []
        for _ in range(9):
            start = time.perf_counter_ns()
            for _ in range(24):
                fn()
            chunks.append((time.perf_counter_ns() - start) / 24)
        return statistics.median(chunks) / 1e6

    table = torch.tensor(inv.table, dtype=torch.float32)
    out = {}
    for batch in (1, 4, 8, 16, 32):
        sample = rows[:: max(1, len(rows) // batch)][:batch]
        ids = torch.zeros(len(sample), max(map(len, sample)), dtype=torch.int32)
        for i, r in enumerate(sample):
            ids[i, : len(r)] = torch.tensor(r)
        gs = int(table[ids.long(), 0].max()) + 1
        vals = {}
        m = nets[1]
        for tag, net in zip(("old", "cross"), nets):
            ms = bench(lambda: net(table, ids, gs))
            vals[tag] = dict(ms=ms, C_per_second=batch * 1000 / ms)
        r = table[ids.long()]
        g = r[:, :, 0].long()
        x = m.encode(torch.cat((m.ids(r[:, :, 1:4].long()).flatten(-2), r[:, :, 4:]), -1))

        def pool(z):
            return z.new_zeros((len(z), gs, z.size(-1))).scatter_add_(
                1, g.unsqueeze(-1).expand_as(z), z * (ids != 0).unsqueeze(-1)
            )

        groups = pool(x) / 5
        local = torch.cat((x, groups.gather(1, g.unsqueeze(-1).expand_as(x))), -1)
        players = m.player(local)
        e = pool(m.enemy(local))[:, 1:] / 2
        p = pool(players)[:, 0] / 5
        eq = torch.cat((e, e.sum(1, keepdim=True).expand_as(e) / 3), -1)
        mask = (g == 0) & (ids != 0)

        def cross():
            w = (
                (torch.bmm(m.query(eq), m.key(players).transpose(1, 2)) * 0.25)
                .masked_fill(~mask[:, None, :], -1e9)
                .softmax(-1)
            )
            return torch.bmm(w, m.value(players))

        vals["read_only_ms"] = bench(cross)
        vals["old_broadcast_only_ms"] = bench(lambda: p[:, None].expand_as(e))
        out[batch] = dict(entities=ids.shape[1], enemy_slots=gs - 1, **vals)
    write(
        OUT / "inference-cost.json",
        dict(device="deployed CPU, 1 thread, median of 9 x 24 calls, no encoding", batches=out),
    )


if __name__ == "__main__":
    main()
