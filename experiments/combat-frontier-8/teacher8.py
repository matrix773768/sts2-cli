"""Frozen TREE-10 native on difficult cells. Only the physical job is prefixed."""
from native8 import *
from swap_f6 import paired
from matches7 import gettree
def teacher():
    import inspect,textwrap
    v,cfg=gettree()
    src=textwrap.dedent(inspect.getsource(h.port.live.Host.native))
    pos="w,r=self.lab.run"
    assert src.count(pos)==1
    ns=dict(vars(h.port.live))
    exec(src.replace(pos,"q.update(self.off8)\n    "+pos),ns)
    v.force8=ns['native'];v.full8=dict(v.cfg,**cfg)
    return v
def continuation(e,b,seq,j,key):
    e.off8=dict(audit_force=seq,resalt_at=j,resalt_key=key)
    x=e.force8(e,b,e.full8)
    assert x['tape'][:len(seq)]==seq and (not x['log']or x['log'][0][0]==len(seq)),(seq,x['tape'],[l[0] for l in x['log']])
    return x
def trial(tag):
    guard();data=[]
    for r,b in subset('pilot'):
        z=get(W/'cal1/Plan'/(r['id']+'.gz'))['doc']['result']['world']
        for l in [next(x for x in z['search_log']if x['step']==0),next(x for x in z['search_log']if x['step']>=5 and 'offer'in x['f6'])]:
            j=l['step'];data.append((r,b,j,[z['tape'][:j]+t for t in l['f6']['offer']['words'][:2]]))
    with closing(teacher())as e,closing(h.port.Paired())as obs:
        for i,(r,b,j,paths)in enumerate(data):
            for m,seq in enumerate(paths):
                key=751001300000000+i
                t=time.perf_counter()
                x=continuation(e,b,seq,j,key)
                dt=time.perf_counter()-t
                f=paired(obs,b,x['tape'],j,key)
                assert f[-1]['settled']==x['settled']
                log(W/tag/f'{i}-{m}.gz',dict(r=r,seq=seq,j=j,x=x,key=key,dt=dt,root=f[j]))
                print(r['id'],j,m,x['settled'],round(dt,3),flush=True)
if __name__=='__main__':trial(sys.argv[1])
