"""Cold replay of the single open-combat result via the default entry."""
from common_p2 import *
from run_p2 import bounded
from continue_p2 import OPEN

def check_cap():
    cfg = verify_lock()
    sys.path.insert(0, str(R/'engine/OuterBuild'))
    import official20
    with official20.Official() as session:
        w, r = session.actual(OPEN)
    a = load(O/'prefix.gz')
    assert r['outer'] == 'P2' and r['status'] == 'ActionLimit'
    assert r['prefix_verified'] and not r['verified'] and r['verification'] == 'FULL-prefix'
    assert r['clear1'] and r['clear2'] is None
    assert r['signature'] == a['signature'] and r['model_requests'] == a['model_requests']
    assert w['tape'] == a['world']['tape'] and len(w['tape']) == 2500
    assert w['ov_end'] == a['world']['ov_end']
    data = {k:r[k] for k in ('seed','signature','outer','status','verification','clear1','clear2','verified','prefix_verified')}
    assert data['seed'] == OPEN and OPEN in cfg['seeds']
    put(OUT/'limit-replay.json', dict(data, steps=len(w['tape']), source=digest(O/'prefix.gz')))
    print('matched open prefix', OPEN, r['signature'], flush=True)

if __name__ == '__main__':
    if sys.argv[1:2] == ['child']:
        assert sys.stdin.readline().strip() == 'begin'
        check_cap()
    else:
        sys.exit(bounded('limit-replay'))
