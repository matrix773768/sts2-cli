"""Read only the two published natural traces. Never consult an actor or emit new trials."""
import argparse
from night8 import DOC, OUT, LOG, digest, get, sha, raw, read, table, watch
import os
import subprocess
import orjson

G3 = 'f49d7ec50373cf55ea61a939084fe244092029a16cf2120346df9ce621f9d9bd'


def native(world, prefix, moves, settled, rows):
    # Same single-request protocol as trusted restore1.request. Replay existing indices only.
    space = watch()
    assert space['free'] > 100 * 10**9 and space['ram'] >= 4 * 10**9 and space['ac'] == 1, space
    assert not (OUT/'hold').exists()
    lab = LOG/'combat-optimal-5/run01/build/g3/lab.exe'
    assert digest(lab) == G3
    env = dict(os.environ)
    for name in ('OPTIMAL_4', 'OPT5_CELL'):
        env.pop(name, None)
    req = dict(seed=world, prefix=prefix, actions=moves, init=True)
    data = orjson.dumps(req, option=orjson.OPT_SORT_KEYS) + b'\n'
    res = subprocess.run([lab, 'lab'], input=data, stdout=subprocess.PIPE, check=True, env=env)
    frames = orjson.loads(res.stdout)
    assert len(frames) == 1 + len(moves)
    assert frames[0]['board']['hp'] == settled['entry']
    assert frames[-1]['settled'] == settled['hp']
    for before, after, row in zip(frames[:-1], frames[1:], rows, strict=True):
        assert before['detail'][row['a']] == row['op']
        assert (after['index'], after['paid']) == (row['a'], row['paid'])


def playback(arm, index, *, g3=False, actions=False):
    assert (arm, index) in [('T', 0), ('K', 4)]
    path = f'natural/{arm}/{index:04}.gz'
    summary, = [r for r in table(DOC/'NATURAL.csv') if r['arm'] == arm and int(r['i']) == index]
    shots = table(DOC/f'REPLAY_{arm}.csv')
    sig = digest(OUT/path)
    assert sig == summary['receipt'] and summary['completed'] == summary['clear2'] == '1'
    if (DOC/'SEAL.json').exists():
        seal = read(DOC/'SEAL.json')
        assert seal['closed_sha256'] == digest(OUT/'closed.json')
        manifest = get('closed.json')
        assert manifest['private'][path][1] == sig
        for key in ('NATURAL.csv', f'REPLAY_{arm}.csv'):
            assert manifest['docs'][key][1] == digest(DOC/key)
    d = get(path)
    issue = get(f'issued/natural/{arm}/{index:04}.json')
    assert issue['pin'] == digest(OUT/'freeze.json') and issue['at'] <= d['at']
    assert (d['arm'], d['i'], d['donor']) == (arm, index, summary['donor'])
    r = d['result']
    assert r['valid'] and not r['attempt'] and r['cfg'] == get('freeze.json')['natural_config'][arm]
    w = r['world']
    boundary = r['proof']['boundary']
    assert r['proof']['actual'] and r['proof']['outside'] and not boundary['death']
    assert boundary['milestones'] == w['act2_milestones'] and boundary['end'] == w['ov_end']
    assert w['status'] == r['status'] == summary['status'] == 'Boss2Clear'
    assert w['steps'] == len(w['tape']) == int(summary['steps']) == boundary['steps']
    assert sha(raw(w['tape'])) == summary['tape_sha256']
    assert len(shots) == int(summary['n'])
    print('fight floor cell encounter policy HP_in HP_out paid drinks moves')
    fees = drinks = steps = stop = 0
    for j, (e, s, t, shot) in enumerate(zip(w['ov_fights'], w['settled'], r['fights'], shots, strict=True), 1):
        h = t['result']
        rows = h['rows']
        offset = e['step']
        assert offset >= stop and offset == s['entry_step'] == t['offset']
        assert h['won'] and s['win'] and 'gap' not in h
        assert s['entry'] == h['entry']['first']['board']['hp'] == rows[0]['hp']
        assert s['hp'] == h['hp'] and s['enc'] == e['enc']
        moves = [v['a'] for v in rows]
        stop = offset + len(moves)
        assert moves == w['tape'][offset:stop]
        assert s['actions'] == [[offset+j0, v['a'], v['op']] for j0, v in enumerate(rows)]
        assert h['drinks'] == s['potions'] == sum(v['op'].startswith('DrinkPotion') for v in rows)
        assert h['paid'] == sum(max(a-b, 0) for v in rows for a, b in v['paid'])
        b = e['entry']
        route = 'E58' if 'math' in h else 'native'
        cell = str(b['act']) + s['room']
        check = dict(i=index, arm=arm, j=j, cell=cell, floor=e['floor'], enc=e['enc'], step=offset,
                     route=route, outer_hp=b['hp'], entry=s['entry'], start_delta=s['entry']-b['hp'],
                     hp=s['hp'], won=1, drink=s['potions'], paid=h['paid'], gold=b['gold'],
                     deck=len(b['deck']), relics=len(b['relics']), belt=len(b['potions']),
                     actions=len(moves), move_sha256=sha(raw(moves)))
        assert shot == {k: str(v) for k, v in check.items()}, j
        if g3:
            native(w['world'], w['tape'][:offset], moves, s, rows)
        print(j, e['floor'], cell, e['enc'], route, s['entry'], s['hp'], h['paid'], s['potions'], len(moves))
        if actions:
            for step, _, name in s['actions']:
                print('  ', step, name)
        fees += h['paid']
        drinks += s['potions']
        steps += len(moves)
    assert fees == int(summary['paid']) and drinks == int(summary['drink'])
    assert w['ov_end']['hp'] == int(summary['end_hp'])
    print('OK', arm, index, w['status'], w['ov_end']['hp'], 'HP, actions', steps,
          'paid', fees, 'drinks', drinks, 'mode', 'G3' if g3 else 'receipts')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('arm', choices=['T', 'K'])
    parser.add_argument('index', type=int)
    parser.add_argument('--g3', action='store_true', help='also replay historical moves in the verified native observer')
    parser.add_argument('--actions', action='store_true', help='print the recorded public moves')
    args = parser.parse_args()
    playback(**vars(args))
