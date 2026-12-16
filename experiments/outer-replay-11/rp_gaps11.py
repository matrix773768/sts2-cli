"""Post-read descriptive diagnostics only. Pure read of RP11 result tables."""
from collections import Counter
import csv
import json
from pathlib import Path
from statistics import fmean
from math import isclose

import numpy as np

ROOT = Path(__file__).resolve().parent / 'results'


def table(name):
    with (ROOT / (name + '.csv')).open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))


def key(r):
    return r['seed'], r['tier'], r['validation'], r['menu']


def describe(rows, opposite):
    # Each selected action is valued over the other menus, not inside
    # a chosen triple. All arms have equal observations per question.
    freq, hp = Counter(), Counter()
    for r in rows:
        m = opposite[key(r)]
        assert m['truth'] == r['truth']
        y = json.loads(r['truth'])
        i, j = int(m['pick']), int(r['pick'])
        category = 'same' if i == j else ('skip' if 3 in (i, j) else 'card')
        freq[category] += 1
        hp[category] += y[j] - y[i]
    n = len(rows)
    rank = fmean(float(r['pair']) for r in rows)
    skip_rank = fmean(float(r['vs_skip']) for r in rows)
    # The first three offers and the skip comparisons each provide three pairs.
    card_rank = 2 * rank - skip_rank
    summed = fmean(float(opposite[key(r)]['gain_vs_uniform']) - float(r['gain_vs_uniform']) for r in rows)
    assert isclose(sum(hp.values()) / n, summed, abs_tol=2e-9)
    return [n, rank, skip_rank, card_rank, fmean(float(r['top']) for r in rows),
            fmean(float(r['target_flat']) for r in rows), freq['skip'] / n, freq['card'] / n,
            hp['skip'] / n, hp['card'] / n, summed]


def additive_gap(details, opp, worlds):
    # Sum three marginal losses, averaging directions, seeds and enemies.
    # Check against the independently generated additive term for every world.
    rng = np.random.Generator(np.random.PCG64(110001))
    seeds = sorted({r['seed'] for r in details}, key=int)
    draws = rng.integers(len(seeds), size=(10000, len(seeds)))
    for arm in ('V7', 'M999-N', 'Abs', 'AbsQ'):
        ref = {r['seed']: -float(r['add']) for r in worlds
               if r['scope'] == 'separate' and r['method'] == arm + '-M' and r['control'] == 'M8'}
        per_world = []
        for s in seeds:
            rows = [r for r in details if r['arm'] == arm and r['seed'] == s]
            skip, card, total = describe(rows, opp)[-3:]
            assert isclose(3 * total, ref[s], abs_tol=2e-8)
            per_world.append([3 * skip, 3 * card, 3 * total])
        val = np.asarray(per_world)
        lo, hi = np.quantile(val[draws].mean(axis=1), [.025, .975], axis=0)
        for k, name in enumerate(('skip', 'card', 'sum')):
            print(arm, name, *(round(v, 6) for v in (val[:, k].mean(), lo[k], hi[k])))


def main():
    details = table('ranking')
    opp = {key(t): t for t in details if t['arm'] == 'other_fold'}
    dead = {t['seed'] for t in table('mechanisms') if t['tier'] == 'BOSS' and int(t['dead'])}
    worlds = table('worlds')
    for a, b in [('M8', 'X8'), ('M8', 'history'), ('L8', 'M2')]:
        subset = [t for t in worlds if t['scope'] == 'boss' and t['method'] == a and t['control'] == b]
        assert all(float(t['delta']) == 0 for t in subset if t['seed'] in dead)
        remaining = [float(t['delta']) for t in subset if t['seed'] not in dead]
        print('Boss excluding double-dead', a, b, len(remaining), round(fmean(remaining), 6))
    print('group arm rows pair skip_pair card_pair top flat skip_diff card_diff skip_hp card_hp total_hp')
    for group in ('all', 'elite', 'boss', 'boss_non_dead'):
        points = [t for t in details if group == 'all' or t['tier'].lower() == group or
                  (group == 'boss_non_dead' and t['tier'] == 'BOSS' and t['seed'] not in dead)]
        for arm in ('other_fold', 'V7', 'M999-N', 'Abs', 'AbsQ'):
            rows = [r for r in points if r['arm'] == arm]
            assert len(rows) == len({key(r) for r in points}) * (1 if arm == 'other_fold' else 3)
            print(group, arm, *(round(v, 6) for v in describe(rows, opp)))
    additive_gap(details, opp, worlds)


if __name__ == '__main__':
    main()
