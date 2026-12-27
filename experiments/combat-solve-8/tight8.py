
"""Raise the current lower bound where real rolling prices have not passed."""
from floor8 import *
def run(tag,source,label,turns='9',budget='184000',cap='2520'):
    preflight()
    data=read(Z/f'proof/{source}.gz')
    q=read(Z/f"proof/{data['source']}.gz")
    pool=read(Z/f"stops/{q['source']}.gz")['stops'];out=[]
    total=NS()
    with worker8(tag)as u:
        for x in data['rows']:
            if x['conclusion']!='undecided':continue
            i=x['i'];v=pool[i];g,s=subject(v)
            price=F(x['price']);lower=F(x['lower'])
            goal=math.ceil((price-2)*10**9)
            assert goal>0
            at=NS();cfg=list(map(int,(turns,budget,cap,goal)))
            res=list(map(int,u.call(g,'tight',s,*cfg)))
            duration=NS()-at
            vals=dict(zip(fields,res[:len(fields)],strict=True))
            r=res[len(fields):]
            assert len(r)%7==0 and vals['unit']==10**9
            progress=[r[j:j+7] for j in range(0,len(r),7)]
            assert vals['low']==progress[-1][1] and x['rank']==v['rank']
            assert all(a[1]<=b[1] for a,b in zip(progress,progress[1:]))
            new=max(lower,F(vals['low'],10**9))
            assert new<=price
            o=dict(i=i,rank=x['rank'],at=x['at'],price=x['price'],old=str(lower),lower=str(new),gap=str(price-new),cfg=cfg,
                 conclusion='equal'if new==price else'within'if price-new<=2 else'undecided',elapsed=duration,audit=vals,trend=progress)
            print(i,x['rank'],float(price),float(lower),float(new),round(float(price-new),4),o['conclusion'],vals['states'],
                  len(progress),round(duration/1e9,3),timestamp(),flush=True)
            out.append(o)
    print(Counter(x['conclusion']for x in out),(NS()-total)*1e-9)
    save(f'proof/{label}.gz',dict(tag=tag,source=source,rows=out))
if __name__=='__main__':
    import math
    run(*sys.argv[1:])
