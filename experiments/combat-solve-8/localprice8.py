"""Small exact diagnostics on new-mechanism public stops. Does not pass
reference bounds or choices to the policy under test."""
from inter8 import *
from readproof8 import ended
class Cut(Exception):pass
def compact(s):return (*s[:3],bytes(s[3:]))
def played(u,v,arm,cap):
    g,root=subject(v)
    memo={};active=set();stats=Counter();at=NS()
    def visit(s):
        if ended(s):return F(),0
        k=compact(s)
        if k in memo:return memo[k]
        if len(active)>=40 or k in active:raise Cut('depth')
        if stats['calls']>=cap:raise Cut('work')
        stats['calls']+=1;active.add(k)
        q,_=quote(g,s,u,arm,0)
        if len(active)==1:
            assert arm!='T'or q['path']==v['path']
            stats['first']=q['path'][0]
        immediate=0
        for j,a in enumerate(q['path']):
            assert a in u.menu(g,s)
            c,d,t,den,mass=u.step(g,s,a)
            immediate+=c
            if j+1<len(q['path']):
                assert len(mass)==1 and not t and not d;s=mass[0][1]
        ev=F(immediate);hi=0;stats['atoms']+=len(mass)
        for w,y in mass:
            x,h=visit(y)
            ev+=w*x/den;hi=max(hi,h)
        active.remove(k);memo[k]=ev,hi+immediate
        return memo[k]
    try:
        price,worst=visit(root)
        return dict(arm=arm,status='complete',price=str(price),worst=worst,elapsed=(NS()-at)*1e-9,**stats)
    except Cut as e:
        return dict(arm=arm,status=str(e),elapsed=(NS()-at)*1e-9,**stats)
def lowerbound(u,v,turns,steps,cap):
    # Separate recursive implementation. Rational arithmetic, different
    # traversal order, no access to proposed upper policy. Endpoints not
    # reached within budget have nonnegative residual cost.
    g,start=subject(v);at=NS()
    stats=Counter()
    @lru_cache(None)
    def lower(s,t,h):
        if ended(s):return F()
        if not h or t<0 or stats['expanded']>=cap:
            stats['stopped']+=1;return F()
        stats['expanded']+=1
        best=None
        for a in u.menu(g,s):
            c,d,b,n,row=u.step(g,s,a)
            stats['edges']+=1
            candidate=F(c)
            if t>=b and h>1:
                for w,y in reversed(row):
                    if best is not None and candidate>=best:break
                    candidate+=lower(y,t-b,h-1)*w/n
            best=candidate if best==None else min(best,candidate)
            if best==0:break
        assert best is not None
        return best
    value=lower(start,turns,steps)
    lower.cache_clear()
    return dict(lower=str(value),elapsed=(NS()-at)*1e-9,steps=steps,turns=turns,**stats)
def run(name,label,arm,ids,cap='3400',low='0'):
    preflight();f=read(Z/f'proof/{name}.gz')
    points=read(Z/f"stops/{f['source']}.gz")['stops']
    table={str(v['idx']):v for v in f['rows']}
    cold=read(Z/f'proof/checked-{name}.gz')
    with worker8(f['tag'])as u:
        for key in ids.split(','):
            v=points[int(key)];t=table[key]
            out=dict(idx=int(key),case=t['rank'],tag=f['tag'])
            if int(low):
                out.update(ref=lowerbound(u,v,t['config'][1],t['config'][0],int(low)))
            play=played(u,v,arm,int(cap))
            upper=F(cold[key]['ev'])
            lower=max(F(t['lower'],t['unit']),F(out.get('ref',{}).get('lower','0')))
            assert lower<=upper
            out.update(witness=str(upper),lower=str(lower),play=play)
            if play['status']=='complete':
                p=F(play['price']);assert lower<=p
                out.update(best_hi=str(min(p,upper)),gap_min=str(max(p-upper,F())),gap_max=str(p-lower))
            print(key,v['rank'],out.get('ref'),str(lower),str(upper),play,timestamp(),flush=True)
            save(f'proof/{label}-{key}.json',out)
if __name__=='__main__':run(*sys.argv[1:])
