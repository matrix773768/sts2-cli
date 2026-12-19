"""Validate the selected menu index and tape position for every retained public row."""
from collections import Counter


def measure(item):
    v = item.get('record', item)
    w = v['world']
    assert v['verified'] and v['status'] == w['status'] and w['rows']
    tape = w['tape']
    count = Counter()
    prev = -1
    for row in w['rows']:
        i, k = row['step'], row['action']
        assert prev < i < len(tape) and tape[i] == k
        prev = i
        assert 0 <= k < len(row['menu'])
        assert {'menu', 'offers', 'pre', 'post'} <= row.keys()
        count[row['menu'][k].split(' ')[0]] += 1
    return [v['seed'], w['status'], len(tape), len(w['settled']), dict(count)]
