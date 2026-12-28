"""Online observation projection for large but complete deal laws.
The receiver remains isolated from selection. Recheck against full replay."""
from badlands import *
import details
def step(g,s,a,u,hp,nf,later=False):
    w=env()
    if a==0 and 'board'in nf and g.x[121] and not(s[27]or (s[79] and not(later and s[79]==1 and not any(c[3]and (s[0]>>(8*j)&255) for j,c in enumerate(g.data)))) or s[139]or s[290]or s[356]==2 or s[185]) and not(
        g.enemy in (111,113,118,140) or getattr(g,'ordered',False)or (getattr(g,'variants',False)and not(later and g.enemy==205))):
        b=nf['board']
        # Exact observation after the native step. Never infer an unseen
        # card order, and never renormalize to matching successor states.
        hand=g.bin(b['hand'])
        bag=g.bin(b['top'])+sum(n*g.bit(c) for c,n in b['bag'])
        pile=g.bin(b['discard'])
        got=u.call(g,'observed',s,a,hand,bag,pile)
        if got!=['full']:
            cost,den,n,*parts=map(int,got)
            assert len(parts)==n*388 and n>0
            assert sum(max(0,p-t)for p,t in nf['paid'])==cost
            answers=[]
            for i in range(0,len(parts),388):
                weight=parts[i];z=tuple(parts[i+1:i+388])
                assert 0<weight<=den
                try:w.project8(g,z,b)
                except AssertionError:continue
                if 'Wuppy'in getattr(g,'rel',{}) and 'pet' in nf:assert z[171]==nf['pet']
                if z[123]==b['hp']and z[123]>0:answers.append((z,cost,weight,den))
            assert len(answers)==1,(n,len(answers))
            u.hits=getattr(u,'hits',0)+1
            return answers[0]
    return w.edge8(g,s,a,u,hp,nf)
def recent(*args):return step(*args,later=True)
def check(tag='v15',src='steady'):
    w=details.install();f=fresh();spec=get(src+'/lock.json')
    checks=0
    with observe(tag)as u:
        for key in spec['keys']:
            for arm in spec['arms']:
                v=get(f'{src}/{key}-{arm}.gz')
                assert v['ok']
                g=gate(f[key]['frame']|v['facts'])
                for i,t in enumerate(v['steps'][:-1]):
                    if t['a']!=0:continue
                    s=tuple(t['s'])
                    z,p,r,d=step(g,s,0,u,s[123],t['frame'])
                    assert tuple(v['steps'][i+1]['s'])==z and p==t['paid'] and t['num']*d==r*t['den'],(key,arm,i)
                    checks+=1
        print(checks,u.hits)
        save(f'{src}/landing.json',dict(checked=checks,optimized=u.hits,build=tag))
def select():
    grid={'R':land(3),'T':land(3,108000),'A':land(3,36000,1),'C':land(3,36000,6,3,9,16)}
    suite(grid,'v15','passage2',['22_2','18_8','0_7','1_7','12_6','14_8','30_6','13_4'],entry=gate)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
