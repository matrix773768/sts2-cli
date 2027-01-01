"""The crossed policies run every fight from scratch. No neighboring trajectory is consulted."""
from demo11 import *
def swap(part,parts):
    verify('CONFIRM')
    panel=read(H/'panel-hard.gz')
    preload(['KB']);t=tick('swap'+part,True)
    with closing(connect())as host:
        for i,(r,b) in enumerate(panel):
            if i%int(parts)!=int(part):continue
            for mode in ('NB','BN'):
                p=W/'cross'/mode/(r['id']+'.gz')
                if p.exists():continue
                z=run(host,b,mode,save=True)
                store(p,dict(case=r,b=b,mode=mode,cfg=host.opts,result=z,offline=None))
            if i%10==0:print(i,flush=True)
            guard(False)
        assert not host.identity()['denied']
    log(H/('swap'+part+'.json'),dict(start=t,end=tick('swap'+part)))
if __name__=='__main__':swap(*sys.argv[-2:])
