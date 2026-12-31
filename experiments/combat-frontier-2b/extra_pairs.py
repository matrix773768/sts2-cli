"""Pre-registered chronological extension of the same development-only tape."""
from bridge_read import *
NAME='later'
def extra_ticket(label,g,k):
    assert label==NAME
    return common('same',g,k+32)
def register():
    safe()
    a=data('recheck/same.gz')
    cases=a['cases'];lock=confirm_plan()
    assert all([extra_ticket(NAME,g,k)for k in range(64)]==lock['draws'][32:96]for g in cases)
    obj=dict(a,label=NAME,n=64,utc=now(),tickets=hashlib.sha256(orjson.dumps(lock['draws'][32:96])).hexdigest())
    put('recheck/later.gz',obj)
    stamp('LOCK-LATER',dict(columns=[32,96],label=NAME,n=64,resource='PAIR-EXTEND.md'),
         [OUT/'recheck/later.gz',DOC/'PAIR-EXTEND.md',DOC/'LOCK-MATCHED.json'])
def run(lane,total):
    # Keep the stopping time local to the scheduler; no engine modification.
    src=inspect.getsource(scope.eq.run)
    line='    with closing(port.Host(tag))as host,closing(port.Paired())as probe:'
    assert src.count(line)==1
    base='        for num,(j,k)in enumerate(jobs):'
    assert src.count(base)==1
    edited=src.replace(base,base+'\n            if __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat()>="2026-12-31T09:10:00":return')
    source=inspect.getsource(retry.worker)
    env=dict(vars(retry),ticket=extra_ticket,edited=edited)
    exec(source.replace('text=inspect.getsource(eq.run)','text=edited'),env)
    env['worker'](NAME,lane,total)
if __name__=='__main__':
    s=sys.argv[1]
    if s=='lock':register()
    if s=='play':run(*map(int,sys.argv[2:]))
    if s=='verify':bind(sentinel.run_audit,ticket=extra_ticket)(NAME,*map(int,sys.argv[2:]))
    if s=='report':bind(sentinel.total,ticket=extra_ticket)(NAME)
