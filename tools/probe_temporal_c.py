"""Bounded arithmetic and CPU-kernel spot checks for the temporal C audit."""
from argparse import ArgumentParser
from fractions import Fraction
from itertools import combinations, permutations
import json


def first_access(top, middle, bottom, discard, quotas):
    """Exact only for static pools and supplied effective base-draw quotas."""
    ranks = [Fraction(0)] * sum(map(len, (top, middle, bottom, discard)))
    result = []
    count = 0
    for q in quotas:
        count += q
        layers = [top, middle, bottom, discard]
        offset = 0
        for i, pool in enumerate(layers):
            if i % 2:
                p = Fraction(min(max(0, count - offset), len(pool)), len(pool)) if pool else Fraction(0)
                ranks[offset:offset + len(pool)] = [p] * len(pool)
            else:
                for j in range(len(pool)):
                    ranks[offset + j] = Fraction(count > offset + j)
            offset += len(pool)
        result.append(tuple(ranks))
    return result


def exact_checks():
    checked = 0
    for layers, quotas in [
        (((), tuple(range(6)), (), ()), (3, 3)),
        (((0,), (1, 2, 3), (4, 5), (6, 7, 8)), (2, 3, 3, 5)),
        (((), (), (), (0, 1, 2)), (0, 2, 1, 5)),
        (((0, 1), (2, 3, 4), (5,), (6, 7, 8, 9)), (2, 5, 0, 5)),
        (((), (), (), ()), (5,)),
    ]:
        top, middle, bottom, discard = layers
        orders = [top + m + bottom + d for m in permutations(middle) for d in permutations(discard)]
        f = first_access(*layers, quotas)
        cumulative = 0
        for t, d in enumerate(quotas):
            cumulative += d
            for j, v in enumerate(f[t]):
                observed = Fraction(sum(j in p[:cumulative] for p in orders), len(orders))
                assert v == observed and (t == 0 or v >= f[t-1][j])
                assert sum(f[k][j] - (f[k-1][j] if k else 0) for k in range(t+1)) == v
                checked += 1
    h = first_access((), tuple(range(10)), (), (), (5, 5))
    assert h[0] == (Fraction(1, 2),) * 10 and h[1] == (Fraction(1),) * 10
    hands = list(combinations(range(4), 2))
    dependent = [(0, 1), (2, 3)]
    for distribution in (hands, dependent):
        assert all(Fraction(sum(j in hand for hand in distribution), len(distribution)) == Fraction(1, 2)
                   for j in range(4))
    joint = [Fraction(p.count((0, 1)), len(p)) for p in (hands, dependent)]
    assert joint == [Fraction(1, 6), Fraction(1, 2)]
    return {"instance_window_assertions": checked, "ten_card_example": ["1/2", "1"],
            "same_marginals_joint": list(map(str, joint))}


def kernels(batch, cards, enemies):
    import torch
    import torch.utils.benchmark as benchmark

    g = torch.Generator().manual_seed(1200)
    h, t, dk, dv, groups = 4, 4, 8, 8, 6
    k = torch.randn((batch, h, cards, dk), generator=g) * 0.2
    v = torch.randn((batch, h, cards, dv), generator=g) * 0.2
    q = torch.randn((batch, h, t+1, enemies, dk), generator=g) * 0.2
    q_twice = torch.cat((q[:, :, :t], q[:, :, :t], q[:, :, t:]), dim=2)
    zone = torch.randint(0, groups, (batch, cards), generator=g)
    zone = torch.nn.functional.one_hot(zone, groups).transpose(-1,-2).float()
    schedule = torch.rand((2*t+1, groups), generator=g)
    # Direct has the opportunity to reuse qK for each step/cumulative pair.
    coefficients = (schedule @ zone[:, None]).unsqueeze(-2)

    def direct():
        dots = (q.flatten(2, 3) @ k.transpose(-1, -2)).reshape(batch, h, t+1, enemies, cards)
        dots = torch.cat((dots[:, :, :t], dots[:, :, :t], dots[:, :, t:]), dim=2)
        return ((dots * coefficients).flatten(2, 3) @ v).reshape(batch, h, 2*t+1, enemies, dv)

    def grouped():
        outer = (v[..., :, None] * k[..., None, :]).flatten(-2)
        pools = zone[:, None] @ outer
        matrices = (schedule @ pools).reshape(batch, h, 2*t+1, dv, dk)
        return q_twice @ matrices.transpose(-1, -2)

    before, after = direct(), grouped()
    torch.testing.assert_close(before, after, atol=2e-6, rtol=2e-5)
    times = [benchmark.Timer(stmt="fn()", globals={"fn": f}, num_threads=1)
             .blocked_autorange(min_run_time=0.18).median * 1e6 for f in (direct, grouped)]
    return dict(B=batch, N=cards, E=enemies, direct_us=round(times[0], 2),
                grouped_us=round(times[1], 2), max_abs=float((before-after).abs().max()))


def main():
    parser = ArgumentParser()
    parser.add_argument("--cpu", action="store_true")
    opt = parser.parse_args()
    print(json.dumps(exact_checks(), ensure_ascii=False))
    if opt.cpu:
        import torch
        torch.set_num_threads(1)
        print("torch", torch.__version__)
        for shape in ((1, 16, 1), (8, 20, 1), (24, 24, 3), (8, 48, 5)):
            print(json.dumps(kernels(*shape)))


if __name__ == "__main__":
    main()
