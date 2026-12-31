"""Frozen TREE-10 diagnostic. Uses the real historical path, never queried from the new engine."""
from host_f6 import load_cases
from lab_f6 import *
def tree(group,name):
    guard(True);setup()
    prev.live.binary=old.fac.live_bin
    cfg=get(L/'combat-tree-10/run01/freeze.json')['cfg']
    cases=load_cases(group)
    with closing(port.Host('confirm1',math=True))as h:
        for r,b in cases:
            guard()
            e=port.base(r,h.probe)
            assert e['prefix']==b
            t=tick()
            x=h.play(e,cfg)
            assert x['proof']
            print(r['id'],x['backend'],x['settled'],round((tick()-t)/1e9,2),flush=True)
            record(W/name/'T'/(r['id']+'.gz'),dict(case=r,b=b,mode='T',control=x,cfg=cfg))
        record(HOST/(name+'-tree.json'),dict(host=h.dir.name,loaded=h.c.lab.proc_events,config=cfg))
if __name__=='__main__':tree(*sys.argv[1:])
