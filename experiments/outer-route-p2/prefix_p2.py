"""Same exact research actor and key. Reproduce the capped tape with a strict open-combat reader."""
from common_p2 import *
from continue_p2 import OPEN
import run_p2
sys.path.insert(0,str(R/'engine'))
from OuterRoute.session import run_full
def capture():
    cfg=verify_lock()
    assert OPEN in cfg['seeds']
    run_p2.setup()
    sys.modules['live_or'].actor.begin()
    layer=run_p2.live.live
    a=run_full(layer,OPEN)
    w=a['world']
    first=load(next((O/'debug').glob(f'{OPEN}-*.gz')))
    for field in ['tape','rows','ov_fights','act2_milestones','ov_end','od_entries','settled']:
        assert w[field]==first['world'][field],field
    assert a['status']=='ActionLimit' and a['model_requests']==first['model_requests']
    a['signature']=sig(run_p2.live.od_run.core(a))
    a['arm']='P2'
    a['query']=[dict(step=q['step'],boss=q['boss'],after=q['after'],public=sig(q['public']),nodes=sig(q['nodes'])) for q in a.pop('inputs')]
    save(O/'prefix.gz',a)
    print('identical prefix',len(w['tape']),len(a['model_requests']),flush=True)
if __name__=='__main__':
    if sys.argv[1:2]==['child']:
        assert sys.stdin.readline().strip()=='begin'
        capture()
    else:sys.exit(run_p2.bounded('prefix'))
