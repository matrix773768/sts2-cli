
"""Lower bounds for cold-verified policy graphs. All gaps computed as fractions."""
from inter8 import *
fields='unit low states moves rows cuts zero positive checked physical largest search_ns verify_ns'.split()
def below(u,g,s,cfg):
    at=NS()
    vals=list(map(int,u.call(g,'lower',s,*cfg)))
    assert len(vals)==len(fields)
    x=dict(zip(fields,vals),cfg=cfg,elapsed=NS()-at)
    assert x['unit']==10**9 and x['largest']>=x['low']
    return x
def run(tag,source,label,ids='all'):
    preflight()
    q=read(Z/f'proof/{source}.gz');pool=read(Z/f"stops/{q['source']}.gz")['stops']
    out=[];count=Counter()
    with worker8(tag)as u:
        for x in q['results']:
            i=x['i']
            if x['status']!='complete'or ids!='all'and str(i)not in ids.split(','):continue
            v=pool[i];g,s=subject(v)
            exact=F(x['price']);old=F(x['lower']);lb=old;steps=[]
            assert v['rank']==x['rank']
            for t,b,a in [(0,16000,420),(1,16000,420),(2,16000,420),(3,54000,600),(4,120000,1200)]:
                if not exact or t>=3 and (exact==lb or (x['quote']and exact-lb<=2 and i not in (157,283,601))):break
                y=below(u,g,s,(t,b,a));steps.append(y)
                lb=max(lb,F(y['low'],y['unit']))
                assert lb<=exact
            gap=exact-lb;status='equal'if not gap else'within'if gap<=2 else'undecided'
            out.append(dict(i=i,rank=v['rank'],at=x['quote'],price=str(exact),old=str(old),lower=str(lb),
                         gap=str(gap),before=x['conclusion'],conclusion=status,progress=steps))
            count[status]+=1
            if x['conclusion']=='undecided' or x['quote']==0:
                print(i,v['rank'],round(float(exact),3),round(float(old),3),round(float(lb),3),
                      round(float(gap),4),status,sum(z['states']for z in steps),timestamp(),flush=True)
    print(count,sum(sum(y['elapsed']for y in r['progress'])for r in out)/1e9)
    save(f'proof/{label}.gz',dict(tag=tag,source=source,rows=out))
if __name__=='__main__':run(*sys.argv[1:])
