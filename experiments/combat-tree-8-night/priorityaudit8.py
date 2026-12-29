"""Offline readback of K/R priorities and net prices. Does not load any policy or engine."""
from collections import Counter, defaultdict
from copy import deepcopy
from math import isfinite
import gzip

import orjson
from night8 import OUT, DOC, get, sha, table, digest, info
from post8 import report, receipt, check_light


def quoted(q, arm):
    # Reconstruct the stable tie breaks from the wire fields, independently of the Rust sort.
    costs = [r[2] for r in q['q']]
    final = [r[3] for r in q['q']]
    n = len(costs)
    assert 2 <= n <= 12 and n == len(q['menus']) == len(q['expanded'])
    assert all(isfinite(v) for v in costs + final)
    base = sorted(range(n), key=costs.__getitem__)
    assert base[:2] == q['base']
    ranked = sorted(base, key=final.__getitem__)
    assert ranked[:2] == [q['winner'], q['rival']]
    picks, depths, marks = q['window']
    assert len(marks) == q['n'] == 8 and depths == [4] * 4 and q['count'][6] == 8*n
    scores = []
    for k, (index, score, components) in enumerate(marks):
        assert k == index and len(components) == 7 and all(isfinite(v) and v >= 0 for v in components)
        # Only the winning comparison's feature vector is on the wire.
        # Its denominator must correspond to one of the other two front runners.
        assert isfinite(score) and any(
            abs(score - sum(components)/(1 + abs(costs[j]-costs[base[0]])/7)) < 1e-8
            for j in base[1:3])
        scores.append(score)
    order = sorted(range(8), key=lambda i: -scores[i])
    assert picks == (order[:4] if arm == 'K' else [0,1,2,3])
    deviation = 0.0
    for j, (pos, other, target, net) in enumerate(q['expanded']):
        assert pos == j and target == 0 and other == base[int(j == base[0])]
        assert isfinite(net)
        deviation = max(deviation, abs(net-final[j]))
    assert deviation < 1e-7
    distinct = scores[order[3]] > scores[order[4]]
    tied = scores[order[0]] == scores[order[-1]]
    delta = sorted([abs(x-y) for x,y in zip(costs,final,strict=True)])
    return Counter(roots=1, candidates=n, marked=8, all_equal=int(tied), zero=int(not any(scores)),
                   clear_cut=int(distinct), tied_cut=int(not distinct), selected_new=len(set(picks)-set(range(4))),
                   new_set=int(set(picks) != set(range(4))), flipped=int(q['winner'] != base[0]),
                   initial_rival=int(q['winner'] == base[1]), outside_top2=int(q['winner'] not in base[:2]),
                   full_change=sum(v > 1e-7 for v in delta), selected=4*n, retained=4*n), deviation


def negative(q):
    rejected = 0
    for edit in range(4):
        altered = deepcopy(q)
        if edit == 0:
            altered['expanded'][0][-1] += 1
        if edit == 1:
            altered['window'][0].reverse()
        if edit == 2:
            altered['window'][2][0][1] = -1
        if edit == 3:
            altered['base'].reverse()
        try:
            quoted(altered, 'K')
        except AssertionError:
            rejected += 1
    assert rejected == 4
    return rejected


def run():
    frozen = get('freeze.json')
    pin = digest(OUT/'freeze.json')
    assert pin == get('allocation.json')['pin'] == get('review/disk.gz')['pin']
    for c, group in frozen['cells'].items():
        k = group['config']['K']
        assert k['event'] == 3 and dict(k, event=4) == group['config']['R']
        assert k['samples'] == 8 and k['extend'] == 4 and k['turns'] == 2
        assert all(k.get(key, default) == default for key, default in
                   [('portion',.5), ('short',3), ('mix',1), ('anchor',0), ('hinge',False)])
        assert frozen['natural_config']['K'] == dict(k,math=True)
    totals = defaultdict(Counter)
    error = defaultdict(float)
    bad = 0

    def check(origin, group, arm, data):
        nonlocal bad
        for row in data['rows']:
            q = row['s']
            if 'winner' not in q:
                continue
            counts, diff = quoted(q,arm)
            if not bad and arm == 'K':
                bad = negative(q)
            for scope in ('All',group):
                key = (origin,arm,scope)
                error[key] = max(error[key],diff)
                totals[key].update(counts)

    def blob(key, expected):
        material = (OUT/key).read_bytes()
        assert sha(material) == expected, key
        return orjson.loads(gzip.decompress(material))

    disk = get('review/disk.gz')['rows']
    for idx, d in enumerate(get('allocation.json')['items']):
        if idx % 128 == 0:
            check_light()
        for arm in 'KR':
            status, sig = disk[idx][arm]
            saved = blob(f"fixed/{arm}/{d['id']}.gz",sig)
            assert saved['status'] == status and saved['arm'] == arm and saved['slot'] == idx
            if status != 'FULL':
                assert (arm,d['id'],status) == ('K','2Weak-244','blindfold-projection')
                continue
            check('fixed', d['cell'], arm, saved['result'])
    for row in table(DOC/'NATURAL.csv'):
        if row['arm'] != 'K':
            continue
        check_light()
        x = blob(f"natural/K/{int(row['i']):04}.gz",row['receipt'])
        for t in x['result']['fights']:
            result = t['result']
            if 'math' not in result:
                entry = result['entry']
                check('natural',str(entry['act'])+entry['enc'][1],'K',result)
    markers = [('fixed','K','All'), ('fixed','R','All'), ('natural','K','All')]
    for key, size in zip(markers, (16526,16614,8778),strict=True):
        c = totals[key]
        assert c['roots'] == size and c['initial_rival']+c['outside_top2'] == c['flipped']
        assert c['selected'] == c['retained'] == 4*c['candidates']
        info(key, dict(c), error[key])
    rows = [dict(origin=k[0],arm=k[1],group=k[2],**c,max_abs_diff=error[k]) for k,c in sorted(totals.items())]
    assert bad == 4
    report('PRIORITY_AUDIT.csv', rows)
    receipt('review/priority.json',dict(freeze=pin, negatives=bad, counts=[r for r in rows if r['group']=='All'],
                                        report=digest(DOC/'PRIORITY_AUDIT.csv')))


if __name__ == '__main__':
    run()
