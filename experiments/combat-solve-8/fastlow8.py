"""Same nonnegative lower recursion. At the remaining-turn cutoff an
immediate payment suffices. Do not serialize the post-cut draw distribution."""
from localprice8 import *
def solve(u,v,turns,steps,cap):
    g,start=subject(v);stats=Counter();t0=NS()
    @lru_cache(None)
    def rec(s,t,h):
        if ended(s):return F()
        if stats['nodes']>=cap:
            stats['limited']+=1;return F()
        stats['nodes']+=1
        best=None
        for a in u.menu(g,s):
            stats['actions']+=1
            c,end=map(int,u.call(g,'charge',s,a))
            x=F(c)
            if best is not None and x>=best:continue
            if h>1 and t>=end:
                c1,_,turn,d,v=u.step(g,s,a)
                assert c1==c and turn==end
                for w,y in reversed(v):
                    if best is not None and x>=best:break
                    x+=rec(y,t-end,h-1)*w/d
            else:stats['no_draw']+=1
            if best is None or x<best:best=x
            if not best:break
        return best
    v=rec(start,turns,steps);rec.cache_clear()
    return dict(lower=str(v),elapsed=(NS()-t0)*1e-9,**stats)
def run(tag,ref,label,arm,ids,cap='6000',limit='10000'):
    preflight();lock=read(Z/f'proof/{ref}.gz');q=read(Z/f"stops/{lock['source']}.gz")['stops']
    rows={str(v['idx']):v for v in lock['rows']}
    witnesses=read(Z/f'proof/checked-{ref}.gz')
    with worker8(tag)as u:
        for key in ids.split(','):
            v=q[int(key)];m=rows[key];cfg=m['config']
            p=played(u,v,arm,int(cap))
            print('policy',key,p,timestamp(),flush=True)
            out=dict(idx=int(key),tag=tag,case=v['rank'],play=p)
            save(f'proof/{label}-policy-{key}.json',out)
            a=solve(u,v,cfg[1],cfg[0],int(limit))
            b=F(witnesses[key]['ev']);lo=max(F(a['lower']),F(m['lower'],m['unit']))
            assert lo<=b
            out.update(ref=a,witness=str(b),lower=str(lo))
            if p['status']=='complete':
                y=F(p['price']);assert y>=lo
                out.update(best_hi=str(min(b,y)),gap_min=str(max(0,y-b)),gap_max=str(y-lo))
            save(f'proof/{label}-{key}.json',out)
            print('independent',key,a,str(b),str(lo),timestamp(),flush=True)
if __name__=='__main__':run(*sys.argv[1:])
