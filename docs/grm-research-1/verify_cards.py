"""Read-only replay of three native development comparisons and two documented cases.
No game installation, optimizer, teacher or inference engine is required."""
import argparse
from pathlib import Path
from verify_release import HERE, receipts, digest, guarded, read, csvs, default_data

def utility(v, initial_hp, pressure):
    remaining = v[1]
    shortage = max(pressure - v[3], 0) if remaining > 0 else 0
    return initial_hp - remaining - 2 * shortage

def plan(paths, hp, p):
    moves, values = [], []
    for menu in paths:
        chosen = min(menu, key=lambda k: (-utility(menu[k], hp, p), len(k), k))
        moves.append(chosen)
        values.append(utility(menu[chosen], hp, p))
    return [values.index(max(values)), moves, values]

def assess(panel, case, actual, predicted, chosen):
    assert len(actual) == len(predicted) == 3
    hp = case['x'][1]
    detail = []
    for p, submitted in zip(case['pressure'], chosen, strict=True):
        assert submitted == plan(predicted, hp, p)
        i, route, _ = submitted
        move = route[i]
        menu = actual[i]
        observed = move
        if panel == 'response':
            while observed not in menu:
                assert observed
                observed = observed[:-1]
        legal = observed in menu and (observed == move or menu[observed][1] == 0)
        score = utility(menu[observed], hp, p) if legal else None
        best = max(utility(v, hp, p) for hand in actual for v in hand.values())
        assert not legal or score <= best
        detail.append(dict(pressure=p, add=i, submitted=move, legal=legal,
                           native_endpoint=menu.get(observed), score=score, optimum=best))
    return dict(tree=actual == predicted, executed=all(t['score'] == t['optimum'] for t in detail), decisions=detail)

def extract(data, files):
    def fetch(name, lock=None):
        path = guarded(data, name)
        n, h = files[name]
        assert path.stat().st_size == n and digest(path) == h, name
        assert lock is None or h == lock, name
        return read(path)
    def rebuild(tag, q, prefix):
        base = 'turn/' + tag + '/'
        commands = fetch(base+'commands.gz')
        assert commands == [c for row in q for c in row['commands']]
        result = []
        for offset in range(0, len(commands), 48):
            raw = [fetch(base+f'raw{offset}-{version}.gz') for version in (0, 1)]
            assert raw[0] == raw[1] and len(raw[0]) == len(commands[offset:offset+48])
            for c, nodes in zip(commands[offset:offset+48], raw[0], strict=True):
                graph = {str(v[0]) if v[0] else '': v for v in nodes}
                assert len(graph) == len(nodes) and graph[''][1:10] == [*c[2:11]]
                for k, v in graph.items():
                    assert not k or k[:-1] in graph
                    assert {k+str(i+1) for i in range(4) if v[18] & (1 << i)} == {a for a in graph if a and a[:-1] == k}
                tree = {k[len(prefix):]: [v[i] for i in (3,4,5,2,6,7,1)]
                        for k,v in graph.items() if k.startswith(prefix)}
                assert '' in tree
                result.append(tree)
        assert len(result) == len(q)*3
        return result
    totals, cases = {}, []
    for panel, tag, sub, names in (
        ('response','response/exam','response',('StrikeIronclad','Dominate')),
        ('multiple','multiple/test','multiple',('nearest','independent')),
        ('recovery','multiple/mid','multiple/readback',('original','same_write'))
    ):
        lock = read(HERE/(panel+'-lock.json'))
        mid = panel == 'recovery'
        probes = panel == 'response'
        question = sub+('/input.gz' if mid else '/public.gz')
        q = fetch(question, lock.get('public'))
        real = rebuild(tag, q, '12' if mid else '')
        assert real == fetch(sub+('/native.gz' if panel == 'multiple' else '/reference.gz'))
        if probes:
            seen = fetch('response/derived.json', lock['derived'])
        store = {}
        for name in names:
            if probes:
                pred = fetch(sub+'/pred/'+name+'.gz', lock['pred'][name])
            elif mid:
                pred = fetch(sub+'/'+name+'.gz', lock['versions'][name]['pred'])
            else:
                pred = fetch(sub+'/pred/'+name+'.gz', lock['predictions'][name]['digest'])
            by = {}
            for i,(row,r) in enumerate(zip(q, pred, strict=True)):
                actual = real[3*i:3*i+3]
                if probes:
                    usable = seen[name][row['entity']][3] and any(str(row['position']+1) in k for k in actual[1])
                    if not usable:
                        by.setdefault('unresolved',[]).append(i)
                        continue
                    outputs, moves = r['paths'], r['choices']
                    group = 'resolved'
                elif mid:
                    outputs, moves = r
                    group = row['kind']
                else:
                    assert r[0] == i
                    outputs, moves = r[1], r[-1]
                    group = row['panel']
                test = assess(panel, row, actual, outputs, moves)
                by.setdefault(group,[]).append(test)
                if (panel,i) in (('response',42),('recovery',1)):
                    if i not in store:
                        store[i] = dict(panel=panel, index=i, source=question, prefix='12' if mid else '',
                                        root=row, native=actual, variants={})
                    store[i]['variants'][name] = dict(paths=outputs, choices=moves, audit=test)
            for g, items in by.items():
                if g == 'unresolved':
                    assert len(items) == 144
                    if 'unresolved' in totals:
                        assert totals['unresolved'] == items
                    totals['unresolved'] = items
                    continue
                z = [len(items),sum(v['tree'] for v in items),sum(v['executed'] for v in items)]
                if probes:
                    table = [t for t in csvs(HERE,'response-verified') if t['arm']==name and t['group']==g]
                    keys = ('n','entire','both')
                elif mid:
                    table = [t for t in csvs(HERE,'recovery-results') if t['arm']==name and t['group']==g and t['extra']=='-1']
                    keys = ('n','tree','execute')
                else:
                    table = [t for t in csvs(HERE,'multiple-results') if t['arm']==name and t['panel']==g and t['field']=='all']
                    keys = ('n','tree','execute')
                assert len(table) == 1 and z == [int(table[0][k]) for k in keys]
                totals['/'.join([panel,name,g])] = z
        cases.extend(store.values())
    assert len(cases) == 2
    return dict(verifier=digest(HERE/'verify_cards.py'), totals=totals, cases=cases)

def verify_local(v):
    assert v['verifier'] == digest(HERE/'verify_cards.py')
    for sample in v['cases']:
        for arm, response in sample['variants'].items():
            t = assess(sample['panel'], sample['root'], sample['native'], response['paths'], response['choices'])
            assert t == response['audit']
            print(sample['panel'], sample['index'], arm, t['decisions'])

if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Do not disable assertions')
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', type=Path, default=default_data(HERE))
    parser.add_argument('--external', action='store_true')
    opt = parser.parse_args()
    _, files = receipts(HERE)
    proof = read(HERE/'card-examples.json')
    verify_local(proof)
    if opt.external:
        assert extract(opt.data, files) == proof
        print('verified against both raw streams', {k:v if k!='unresolved' else len(v) for k,v in proof['totals'].items()})
