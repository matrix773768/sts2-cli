"""Cold replay of compact requests at each native boundary and unfiltered transition receipts."""
from passage2 import aggregate,emit
from north2 import *
from fractions import Fraction
import shelter

def request(h,v,r,key,arm):
    cfg=Setup(**v['cfg'])
    totals=Counter()
    for i,c in enumerate(v['calls']):
        s=v['steps'][c['index']]['s']
        q=quote2(h,v['initial'],cfg,128,s)
        for name,val in zip(NF,q['D'][0],strict=True):
            if name not in NF[10:16]:assert val==c['d'][name],(key,arm,i,name)
        assert q['F']==c['offers']and not c['d']['sampled']
        if not i:
            header=dict(rank=key,donor=r['donor'],room=r['prefix']['room'],arm=arm)
            rows=list(emit(q,header))
            first=q
        totals.update(dict(decisions=1,raw=c['d']['raw'],probes=c['d']['edges'],failed=c['d']['failed'],menus=c['d']['work']))
    return rows,first,totals

def mandatory(g,u,s,a,z,fee):
    # Only the board and actions after the reveal are checked here, with
    # the full kernel distributions, irrespective of membership in a hand.
    c,_,_,den,options=u.step(g,s,a)
    assert c==0 and sum(v for v,_ in options)==den
    probability=Fraction();tested=0
    for w,y in options:
        assert y[79]==2
        # The fourth and fifth targets live outside x[0:3].
        dead=(y[380]==202 and not y[5]and not y[89])or (
            not any((*y[3:6],y[60],y[236],y[89])) and y[55]not in(44,75))
        if y[27]==0 and y[123] and (y[138]or not dead):
            assert u.menu(g,y)==[0]
            charge,_,_,d2,rows=u.step(g,y,0)
        else:
            charge=0;d2=1;rows=[(1,y)]
        assert sum(t for t,_ in rows)==d2
        for t,x in rows:
            tested+=1
            if z!=x[:138]+(0,)+x[139:] or charge+x[138]!=fee:continue
            probability+=Fraction(w*t,den*d2)
    return probability,tested

def replay(w,u,v,r,key,arm):
    g=gate26(r['frame']|v['facts'])
    assert list(g.init)==v['initial']['state']and list(g.code)==v['initial']['code']
    seen=Counter();trace=[]
    for i,t in enumerate(v['steps'][:-1]):
        nf=t['frame'];s=tuple(t['s']);a=t['a']
        if a and not shelter.pending(g,s,a):continue
        old=getattr(u,'hits',0);h=len(getattr(u,'holds',[]))
        if getattr(g,'multi_growth',False):
            w.project8(g,s,v['steps'][i-1]['frame']['board']if i else r['frame']['board'])
        z,c,p,d=shelter.visible(g,s,a,u,s[123],nf)
        assert c==t['paid']and p*t['den']==t['num']*d and z==tuple(v['steps'][i+1]['s'])
        if getattr(u,'hits',0)>old:
            x,fee,weight,den=w.edge8(g,s,a,u,s[123],nf)
            assert x==z and c==fee and weight*d==den*p,(key,arm,i)
            seen['simple']+=1
            trace.append([i,p,d,weight,den])
        if len(getattr(u,'holds',[]))>h:
            mass,count=mandatory(g,u,s,a,z,c)
            assert mass==Fraction(p,d) and count==u.holds[-1][1],(key,arm,i,mass,p,d)
            seen['forced']+=1;seen['tested']+=count
            trace.append([i,p,d,mass.numerator,mass.denominator,count])
    assert seen['simple']==v['online_filter'] and seen['forced']==len(v['holds'])
    return trace,seen

def proof():
    spec=get('north/lock.json')
    assert spec['spec']==pin(OUT/'north/plan.json')
    w=projector();fam=fresh(NAT)
    stats=Counter();data=[]
    with service(TAG)as h,observe(TAG)as u:
        for key in spec['keys']:
            if key in spec['quarantine']:continue
            for arm in spec['arms']:
                guard()
                r=fam[key];source=f'north/{key}-{arm}.gz'
                v=get(source)
                if not v['ok']:continue
                dst=f'cold/north/{key}-{arm}.gz'
                if not (OUT/dst).exists():
                    rows,first,totals=request(h,v,r,key,arm)
                    evidence,more=replay(w,u,v,r,key,arm)
                    totals.update(more)
                    save(dst,dict(source=pin(OUT/source),totals=totals,rows=rows,first=first,checked=evidence))
                q=get(dst)
                assert q['source']==pin(OUT/source)
                stats.update(q['totals']);data+=q['rows']
            print(key,stats['decisions'],stats['simple'],stats['forced'],flush=True)
    print(stats)
    aggregate(data,'NORTH-DEPTH')
    save('cold/forward.json',stats)
def pilot():
    w=projector()
    with service('v34')as h,observe('v34')as u:
        for key,src,arm in [('5_8','quick2','J100'),('4_10','joint-fix','J58')]:
            v=get(f'{src}/{key}-{arm}.gz');r=fresh()[key]
            print(request(h,v,r,key,arm)[2],flush=True)
            print(replay(w,u,v,r,key,arm)[1],flush=True)
if __name__=='__main__':globals()[sys.argv[1]]()
