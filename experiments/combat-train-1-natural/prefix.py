"""User-directed fixed prefix. Original stopped attempt and original study plan stay immutable."""
from natural import *
SMALL=ROOT/'prefix512'
LIMIT=512
def check_small():
    assert now()<END_N-timedelta(minutes=3) and power() and free()>105000000000
    assert not (ROOT/'closed.json').exists() and not any((SMALL/k).exists() for k in ('closed.json','stop.json'))
    assert read(ROOT/'stop.json')['requested']==LIMIT
def dispatch_small():
    check_parent();check_small()
    assert sys.argv[1] in ('rp_complete_n','rp_read_n','rp_check_n')
    for m in (d,d.base,d.base.env,d.base.infra):m.JOB=SMALL
    started=read(ROOT/'start.json')
    if not (SMALL/'start.json').exists():
        assert sys.argv[1]=='rp_complete_n'
        put(SMALL/'start.json',dict(**started,revision=pin(ROOT/'stop.json'),prefix=LIMIT))
    def sample(m,k):
        v=m.sample()
        if (v['free_bytes']<=105000000000 or v['power']['ac']!=1) and not (SMALL/'stop.json').exists():
            put(SMALL/'stop.json',dict(module=k,at=now().isoformat()))
        return v
    d.base.sample=sample
    d.base.main(*sys.argv[1:])
if __name__=='__main__':dispatch_small()
