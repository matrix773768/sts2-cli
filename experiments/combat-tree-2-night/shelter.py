"""Observation after a forced attack. Independent native engine has already stepped."""
from dock2 import *
from fractions import Fraction
import landing
def pending(g,s,a):
    return (a==0 and s[79]==1 and any(c[3] and (s[0]>>(8*j)&255)for j,c in enumerate(g.data))) or (s[79]==2 and s[27])
def visible(g,s,a,u,hp,nf):
    u.witness=None
    if 'board'not in nf or not pending(g,s,a) or not g.x[121] or g.enemy in (111,113,118,140) or getattr(g,'ordered',False) or getattr(g,'variants',False):
        return landing.recent(g,s,a,u,hp,nf)
    w=env();b=nf['board']
    hand=g.bin(b['hand'])
    bag=g.bin(b['top'])+sum(k*g.bit(c)for c,k in b['bag'])
    pile=g.bin(b['discard'])
    got=u.call(g,'shelter',s,a,hand,bag,pile)
    if got==['full']:return landing.recent(g,s,a,u,hp,nf)
    den,total,n,*vals=map(int,got)
    assert 0<n<=total and len(vals)==391*n
    paid=sum(max(0,p-t)for p,t in nf['paid'])
    found=Counter()
    for i in range(0,len(vals),391):
        first,q,d,c=vals[i:i+4];t=tuple(vals[i+4:i+391])
        assert 0<first<=den and 0<q<=d and t[:3]==(hand,bag,pile)
        if b['hp']!=t[123] or t[123]<=0 or paid!=c+t[138]:continue
        if t[138]:
            assert u.menu(g,t)==[0]
            cost,_,_,dd,[(wt,y)]=u.step(g,t,0)
            assert cost==t[138] and dd==wt==1 and y==t[:138]+(0,)+t[139:]
            t=y
        try:w.project8(g,t,b)
        except AssertionError:continue
        # Public pet HP distinguishes equal player HP following extra block.
        if 'Wuppy'in getattr(g,'rel',{}):
            assert 'pet'in nf
            if t[171]!=nf['pet']:continue
        found[t]+=Fraction(first*q,den*d)
    assert len(found)==1
    (z,t),=found.items()
    assert 0<t<=1
    if not hasattr(u,'holds'):u.holds=[]
    u.holds.append([den,total,n,len(found)])
    # The driver has already checked the leading fee is zero and the
    # intermediate menu is forced. Bind this observation to the exact edge.
    u.witness=(tuple(s),a,z,paid,t)
    return z,paid,t.numerator,t.denominator
def cold(label='v34',src='winter',key='5_8',names='Force,J100,Focus,J58'):
    w=projector()
    family=fresh()
    assert get(label+'/build.json')['source']==get('v33/build.json')['source']
    rows=[]
    with observe(label)as u:
        for name in names.split(','):
            v=get(f'{src}/{key}-{name}.gz')
            g=gate26(family[key]['frame']|v['facts'])
            assert g.init==tuple(v['initial']['state']) or list(g.init)==v['initial']['state']
            print(key,name,'variant',getattr(g,'variants',None),flush=True)
            for j,step in enumerate(v['steps']):
                s=tuple(step['s']);a=step['a'];nf=step['frame']
                if not pending(g,s,a)or 'board'not in nf:continue
                t=now();old=len(getattr(u,'holds',[]))
                z,c,p,d=visible(g,s,a,u,s[123],nf)
                dt=now()-t
                assert tuple(v['steps'][j+1]['s'])==z and c==step['paid'] and p*step['den']==step['num']*d
                count=u.holds[-1] if len(getattr(u,'holds',[]))>old else []
                rows.append([name,j,count,p,d,c,dt])
                print(name,j,count,p,d,c,round(dt/1e6,3),flush=True)
    assert rows and any(q[2]for q in rows)
    save(f'{label}/shelter-{src}-{key}.json',rows)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
