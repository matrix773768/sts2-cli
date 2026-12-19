"""Read-only STORAGE-2 receipt and reduced-retention verifier. No restore or cleanup option."""
from observe import (Z, HERE, ROOT, HEAD, get, sha, attrs, long, orjson, hashlib,
                     lines, Counter, defaultdict, sys, os)


def ledger(stages, live=False):
    removed = {}
    previous = get(Z / 'protected.json.gz')
    ban = {p.casefold() for k in ('paid', 'tracked', 'recovery', 'F') for p in previous[k]}
    samples = []
    for stage, digest in stages.items():
        folder = Z / stage
        if stage == 'pilot':
            assert sha(folder / 'verified.json') == digest
            terminal = get(folder / 'verified.json')
            plan = sha(folder / 'plan.gz')
            receipts = [terminal['receipt']]
        else:
            assert sha(folder / 'finished.json') == digest
            terminal = get(folder / 'finished.json')
            plan = terminal['plan']
            receipts = terminal['receipts']
        assert sha(folder / 'plan.gz') == plan
        doc = get(folder / 'plan.gz')
        jobs = doc['items'] if stage == 'pilot' else [v for group in doc['groups'] for v in group[4]]
        j = size = skip = 0
        assert len(list(folder.glob('*-receipt.gz'))) == len(list(folder.glob('*-intent.gz'))) == len(receipts)
        for i, h in enumerate(receipts):
            rf = folder / f'{i:05}-receipt.gz'
            src = folder / f'{i:05}-intent.gz'
            assert sha(rf) == h
            ack, intent = get(rf), get(src)
            req = intent['data']
            assert ack['intent'] == sha(src) and req['i'] == i and req['plan'] == plan
            items = req['items']
            assert items == jobs[j:j+len(items)] and not ack['unresolved']
            j += len(items)
            assert sorted(ack['done'] + list(map(int, ack['skips']))) == list(range(len(items)))
            skip += len(ack['skips'])
            assert sum(items[a][0][5] for a in ack['done']) == ack['allocated']
            size += ack['allocated']
            samples += [[t['at'], t['space']] for t in (intent, ack)]
            for a in ack['done']:
                r, source_hash = items[a]
                p = r[0]
                assert p.casefold() not in ban and p not in removed
                assert r[1] == '6602bf33' and r[3] == 1 and r[5] >= r[4] > 0 and not r[6] & ~8224
                assert source_hash and len(source_hash) == 64
                if p in previous['previous']:
                    assert stage == 'console' and p.endswith('/stdout.log') and previous['previous'][p] == source_hash
                if live:
                    assert not os.path.lexists(long(ROOT / p)), p
                removed[p] = (r, stage)
        assert j == len(jobs) and size == terminal['allocated']
        assert j == terminal['n'] + skip and skip == terminal.get('skips', 0)
    return removed, samples


def compare(stages):
    removed, samples = ledger(stages)
    base, final = [get(Z / (k + '.json')) for k in ('begin', 'end')]
    assert base['scope'] == final['scope'] == sha(Z / 'scope.json')
    assert sorted(base['errors']) == sorted(final['errors'])
    assert all(e == 'reparse' for p, e in base['errors'])
    assert base['tasks'] == final['tasks']
    seen = {}
    change = []
    totals = Counter()
    aliases = {}
    for key in ('begin', 'end'):
        links = defaultdict(list)
        for r in lines(key):
            p = r[0]
            assert r[1] == '6602bf33'
            if r[3] > 1:
                links[tuple(r[1:3])].append(p)
            if r[3] == 1 or len(links[tuple(r[1:3])]) == 1:
                totals[key] += r[5]
                totals[key + '_n'] += 1
            if key == 'begin':
                assert p not in seen
                seen[p] = r
            else:
                old = seen.pop(p, None)
                assert p not in removed, p
                if old != r:
                    change.append([p, old, r])
        aliases[key] = sorted([*k, sorted(v)] for k, v in links.items())
    assert aliases['begin'] == aliases['end']
    assert all('.git/' in p or p.startswith('sts2-rep/experiments/storage-2/') or
               p == 'sts2-rep/docs/storage-2-retention.md' for p, a, b in change), change[:2]
    assert seen.keys() == removed.keys(), (len(seen), len(removed), list(seen.keys() - removed.keys())[:3])
    assert all(r == removed[p][0] for p, r in seen.items())
    totals['other'] = sum(r[5] - (a[5] if a else 0) for p, a, r in change)
    totals['gross'] = sum(a[5] for a in seen.values())
    assert totals['begin'] - totals['end'] == totals['gross'] - totals['other']
    return dict(totals=totals, aliases=aliases['end'], changed=change,
                samples=sorted(samples + [[r[0], r[3]] for s in (base, final) for r in s['samples']]))


def retained(removed):
    p = get(Z / 'protected.json.gz')
    prior = p['previous']
    dropped = sorted(prior.keys() & removed.keys())
    keep = {k: h for k, h in prior.items() if k not in removed}
    for k, v in p['recovery'].items():
        assert keep.setdefault(k, v) == v
    for k, (vol, uid, size, h) in p['F'].items():
        assert keep.setdefault(k, h) == h
        t = attrs(long(ROOT / k))
        assert (t[0], t[1], t[4]) == (vol, uid, size), k
    for k, h in get(Z / 'ct-keep.gz')['protected'].items():
        assert keep.setdefault(k, h) == h
    for i, (k, h) in enumerate(keep.items()):
        if i % 10000 == 0:
            print('retained', i, len(keep), flush=True)
        assert sha(ROOT / k) == h, k
    assert all(not os.path.lexists(long(ROOT / k)) for k in p['paid'])
    return dict(checked=len(keep), previous=len(prior)-len(dropped), old_exclusions=dropped,
                F=len(p['F']), recovery=len(p['recovery']),
                digest=hashlib.sha256(orjson.dumps(keep, option=orjson.OPT_SORT_KEYS)).hexdigest())


def verify(deep):
    a = get(HERE / 'results/receipt.json')
    assert sha(Z / 'closed.json') == a['closed']
    v = get(Z / 'closed.json')
    assert v['base'] == HEAD
    for name, h in v['pins'].items():
        assert sha(Z / name) == h, name
    removed, _ = ledger(v['stages'], live=deep)
    assert len(removed) == a['files'] and sum(x[0][5] for x in removed.values()) == a['gross']
    rec = get(Z / 'delta.gz')
    assert rec['totals']['begin'] - rec['totals']['end'] - a['added'] == a['net']
    if deep:
        assert compare(v['stages']) == rec
        assert retained(removed) == get(Z / 'retained.gz')
        for name, h in get(Z / 'catalog.gz').items():
            assert sha(Z / name) == h, name
    print('STORAGE-2', 'deep' if deep else 'receipts', len(removed), a['gross'], a['net'])


if __name__ == '__main__':
    if not __debug__ or sys.argv[1:] not in ([], ['--deep']):
        raise SystemExit('python -B verify.py [--deep]')
    verify(bool(sys.argv[1:]))
