"""Functional smoke test only. Preselected replay positions cover deaths exclusively."""
from common_p2 import *
from run_p2 import bounded

def check_clear():
    cfg = verify_lock()
    assert all(item['status']=='Death' for item in load(OUT/'accept.json')['rows'])
    item = next(row for row in readcsv(OUT/'settled.csv') if row['status']=='Boss2Clear')
    seed = int(item['seed'])
    reference = load(O/'confirm'/f'{seed}-P2.gz')
    sys.path.insert(0,str(R/'engine/OuterBuild'))
    import official20
    with official20.Official() as session:
        w, r = session.actual(seed)
    assert r['status']==reference['status']=='Boss2Clear' and r['clear1'] and r['clear2']
    assert r['verified'] and r['verification']=='FULL' and r['outer']=='P2'
    assert r['signature']==reference['signature']==item['signature']
    assert r['model_requests']==reference['model_requests']
    assert r['proof']['counts']==reference['proof']['counts']
    for k in ('tape','od_entries','act2_milestones','ov_end','ov_fights','rows'):
        assert w[k]==reference['world'][k]
    fields = {k:r[k] for k in ('seed','signature','outer','status','verification','clear1','clear2','verified')}
    put(OUT/'clear-replay.json',dict(fields,index=cfg['seeds'].index(seed),purpose='first successful opening, API coverage only'))
    print('matched win',seed,r['signature'],flush=True)

if __name__=='__main__':
    if sys.argv[1:2]==['child']:
        assert sys.stdin.readline().strip()=='begin'
        check_clear()
    else:
        sys.exit(bounded('clear-replay'))
