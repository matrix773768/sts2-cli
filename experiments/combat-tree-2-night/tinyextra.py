"""Small supplementary screens use the same budget as HN."""
from tnenv import *
from contextlib import closing
def play(m,tag,dst,arms):
    w=m.init();xs=m.sample()
    cfg=dict(Leaf=m.land(3,0,0),Rotate=m.land(3,34000,mode=16),Tree=m.land(3,36000))
    m.keep(dst+'/plan.json',dict(tag=tag,keys=','.join(xs),arms={a:m.asdict(cfg[a])for a in arms.split(',')},
          code=pin(Path(m.__file__)),harness=pin(HOME/'tinyextra.py')))
    for k,r in xs.items():
        for a in arms.split(','):
            m.guard();path=f'{dst}/{k}-{a}.gz'
            if (OUT/path).exists():continue
            with m.service(tag)as h,m.observe(tag)as u,closing(m.Life())as pr:
                v=m.live(h,pr,u,tag,r,a,cfg[a],entry=m.admit)
                save(path,v)
                print(k,a,v.get('paid'),v.get('won'),round(v['whole']/1e6),len(v.get('steps',[])),v.get('error','')[:120],flush=True)
                if not v['ok']:break
if __name__=='__main__':
    import importlib
    play(importlib.import_module(sys.argv[1]),*sys.argv[2:])
