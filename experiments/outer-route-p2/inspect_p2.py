"""Same-key diagnosis only. Capture the first failing trace before the independent retracer."""
from common_p2 import *
import run_p2
def debug(s):
    assert s in verify_lock()['seeds']
    run_p2.setup()
    live=run_p2.live.live
    orig=live.nv.LAB.evaluation_world
    def inspect(*args,**kwargs):
        a=orig(*args,**kwargs)
        w=a['world']
        save(O/'debug'/f'{s}-{time.time_ns()}.gz',a)
        print('collector',a['status'],a['verified'],w['steps'],w['ov_end']['floor'],w['ov_end']['phase'],
              w['ov_end']['hp'],w['status'],a['proof']['boundary']['death'],len(w['settled']),flush=True)
        return a
    live.nv.LAB.evaluation_world=inspect
    tr=live.paired.TRACE
    old=tr.run
    def diagnostic(seed,tape):
        tr.p.stdin.write(orjson.dumps(dict(seed=seed,tape=tape))+b'\n');tr.p.stdin.flush()
        x=orjson.loads(tr.p.stdout.readline())
        print('trace',[(k,x.get(k)) for k in ['seed','steps','count','open','death','victory','ending','failure']],flush=True)
        save(O/'debug'/f'trace-{seed}-{time.time_ns()}.gz',x)
        return old(seed,tape)
    tr.run=diagnostic
    run_p2.live.play('confirm',s,'P2')
if __name__=='__main__':
    if sys.argv[1:2]==['child']:
        assert sys.stdin.readline().strip()=='begin'
        debug(int(sys.argv[2]))
    else:sys.exit(run_p2.bounded(sys.argv[1]))
