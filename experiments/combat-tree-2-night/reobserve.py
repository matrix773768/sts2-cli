"""Replay filtered observations through the unfiltered law implementation."""
from dock2 import *
import landing
def replay(src='across',tag='v27',family=None,gate=gate26,arms=None):
    w=projector();f=fresh()if family is None else family;spec=get(src+'/lock.json')
    rows=[];checks=0;hits=0
    with observe(tag)as u:
        for key in spec['keys']:
            for arm in arms or spec['arms']:
                v=get(f'{src}/{key}-{arm}.gz')
                if not v.get('online_filter',0):continue
                g=gate(f[key]['frame']|v['facts'])
                assert list(g.init)==v['initial']['state']and list(g.code)==v['initial']['code']
                a0=getattr(u,'hits',0)
                for i,t in enumerate(v['steps']):
                    nf=t.get('frame')
                    if t['a'] or not nf or 'board'not in nf or 'paid'not in t:continue
                    s=tuple(t['s']);old=getattr(u,'hits',0)
                    if getattr(g,'multi_growth',False):
                        w.project8(g,s,v['steps'][i-1]['frame']['board']if i else f[key]['frame']['board'])
                    z,c,p,d=landing.recent(g,s,0,u,s[123],nf)
                    assert c==t['paid']and p*t['den']==d*t['num'],(key,arm,i)
                    if i+1<len(v['steps']):assert tuple(v['steps'][i+1]['s'])==z
                    checks+=1
                    if getattr(u,'hits',0)>old:
                        x,fee,n,b=w.edge8(g,s,0,u,s[123],nf)
                        assert x==z and fee==c and p*b==n*d,(key,arm,i)
                        hits+=1
                        rows.append([key,arm,i,p,d,n,b,c])
                assert getattr(u,'hits',0)-a0==v['online_filter'],(key,arm,a0)
            if len(rows)%10==0:print(key,hits,flush=True)
    print(checks,hits)
    save(f'{src}/observed-{tag}.gz',dict(checked=checks,optimized=hits,rows=rows,tag=tag))
if __name__=='__main__':replay(*sys.argv[1:])
