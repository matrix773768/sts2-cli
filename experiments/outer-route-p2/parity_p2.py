"""Fully independent implementation of the public planner, checked on every revealed menu."""
from common_p2 import *
from run_p2 import bounded
sys.path.insert(0,str(R/'engine'))
from OuterRoute.policy import P2
def verify_batch(p,policy):
    start=time.time()
    rows=[]
    src=load(p)
    for s,history,nodes,expected in src['menus']:
        policy.begin()
        actual=[]
        for v,ref in zip(history,expected,strict=True):
            query=dict(v,nodes=nodes[v['nodes_idx']])
            n,m=policy.decide(query)
            if n!=ref['choice'] or m!=ref:
                raise ValueError((s,ref,m))
            actual.append(m)
        rows.append([s,len(actual),sig(actual)])
    return dict(rows=rows,source=digest(p),wall=time.time()-start,
        code={k:digest(R/'engine/OuterRoute'/k) for k in ('encounters.py','policy.py')})
def run():
    with mutex('parity'):
        policy=P2()
        cfg=verify_lock()
        for i in range(0,cfg['n'],cfg['block']):
            src=O/'audit'/f'{i:04d}.gz';dest=O/'parity'/f'{i:04d}.json'
            t=time.time()
            while not src.exists():
                safe()
                if time.time()-t>540:raise TimeoutError('readback not advancing')
                time.sleep(8)
            safe()
            if not dest.exists():put(dest,verify_batch(src,policy))
            z=load(dest)
            assert z['source']==digest(src)
            print(i+len(z['rows']),sum(x[1] for x in z['rows']),round(z['wall'],1),flush=True)
if __name__=='__main__':
    if sys.argv[1:2]==['child']:
        assert sys.stdin.readline().strip()=='begin'
        run()
    else:sys.exit(bounded('parity'))
