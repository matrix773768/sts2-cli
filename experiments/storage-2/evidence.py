"""Read retained encounter tables without importing the local disposal program."""
from observe import Z, get, stream, sha, Counter, orjson, hashlib, defaultdict
from pathlib import Path


def iterate(value, kind):
    if kind == 'labels':
        assert value['cfg'] and value['records']
        for record in value['records']:
            assert record['label'] and 'k' in record and ('action' in record or 'a' in record)
            yield record['proof']
    elif kind == 'outer3':
        for item in value:
            assert 'job' in item
            yield item['evidence']
    elif kind in ('rank1', 'rank0'):
        for job in value:
            for row in job['attempts'] if kind == 'rank1' else [job]:
                assert 'scenario' in row
                yield from row['options']
    else:
        raise ValueError(kind)


def tables(stage):
    """Each yield binds the old path, its SHA-256, schema, outcomes and retained values."""
    assert stage in ('combatproof', 'labels', 'routes')
    folder = Z / (stage + '-tables')
    index = get(folder / 'index.gz')
    assert sha(folder / 'inputs.gz') == index['source']
    for i, h, rows, skipped, _ in index['parts']:
        path = folder / f'{i:05}.gz'
        assert sha(path) == h
        for row, (source, old_hash, score, digest) in zip(stream(path), rows, strict=True):
            assert hashlib.sha256(orjson.dumps(row)).hexdigest() == digest
            assert row[:2] == [source[0], old_hash] and row[3] == score
            yield row


def check(stage):
    folder = Z / (stage + '-tables')
    incoming = get(folder / 'inputs.gz')
    index = get(folder / 'index.gz')
    roster = {}
    for task in incoming['tasks']:
        if stage == 'routes':
            i, rows = task
            kind = key = stage
        else:
            i, kind, rows, key = task
        assert key == stage
        for row in rows:
            assert row[0] not in roster
            roster[row[0]] = (kind, i)
    coverage = defaultdict(Counter)
    for i, h, rows, skipped, size in index['parts']:
        for path, reason in skipped:
            assert roster.pop(path)[1] == i and reason
        for r, *_ in rows:
            assert roster[r[0]][1] == i
    for path, _, kind, expected, value in tables(stage):
        assert roster.pop(path)[0] == kind
        if kind == 'routes':
            from public_rows import measure
            assert measure(value) == expected
            seed, status, steps, fights, menu = expected
            assert status == 'Death' and str(seed) == path.split('/')[-2]
            coverage['/'.join(path.split('/')[2:-2])].update(files=1, n=sum(menu.values()),
                                                             fights=fights, steps=steps)
            continue
        split = path.split('/')[2] + '/' + (path.split('/samples/')[1].split('/')[0]
                                            if kind == 'labels' else path.rsplit('/', 1)[0].split('experiment-logs/')[1])
        score = Counter()
        for t in iterate(value, kind):
            assert t['verified'] and t['query'] is not None and 'actions' in t
            assert not {'queries', 'actual_proof', 'conditional_B', 'conditional_C'}.intersection(t)
            assert 'entry' in t and 'after' in t
            f = t['fight']
            assert int(f['win']) == int(t['win']) == int(t['status'] != 'Death')
            score.update(n=1, wins=int(f['win']), hp=t['hp'])
        assert dict(score) == expected
        coverage[split].update(files=1, **score)
    assert not roster
    return dict(coverage)


if __name__ == '__main__':
    import sys
    print(check(sys.argv[1]))
