"""Independent lower certificate with physical multiplicities and primitive menus.
Reprice witnesses using the full engine with strict cuts disabled.
"""
from ctxs import *
from measure import msg,decode
from oracle5m import deals,sequences
def minimum(g,h):
    true=[];terminal=[]
    for path,y,r,e,d in sequences(g,h,3,0):
        cost=3*path.count('L')
        if any(y[1:3]):cost+=rules4.end(y,d)[0]
        else:terminal.append(cost)
        true.append(cost)
    return min(true),min(terminal,default=10000)
def certify(u,r,row):
    t,defend,attack,c1,c2,low,*v=row
    g=tuple(v[:11]);b=tuple(v[11:]);j=1 if g[1]else 2
    y=list(g);y[j]=low;y=tuple(y)
    assert not g[3-j]and g[j]>low>0 and c2>c1
    sums=deals(r['mask'],b)
    n=sum(sums.values());num=0;proof=[]
    for (h,left),w in sums.items():
        if h[7]:continue
        high_floor=minimum(g,h)[0];low_cap=minimum(y,h)[1]
        if high_floor>low_cap:
            num+=w*(high_floor-low_cap);proof.append([h,w,high_floor,low_cap])
    assert num>(c2-c1)*n
    def cost(state,cmd):
        return float(u.ask(msg((state,dp.Z,b,3,0),r['mask'],(0,0,50,0),cmd,t-1)))
    a=cost(g,5);z=cost(y,4)
    assert a<1e40 and z<1e40 and a-z+1e-8>=num/n
    return dict(id=r['name'],depth=t,g=' '.join(map(str,g)),b=' '.join(map(str,b)),hp_low=low,
        defend=trial4.show(decode(defend)),attack=trial4.show(decode(attack)),paid_def=c1,paid_atk=c2,
        num=num,den=n,guarantee=num/n-(c2-c1),def_Q=c1+a,atk_Q=c2+z,net=a+c1-z-c2),proof
def main():
    u=Engines('fast');rows=[];proof=[];summary=[]
    try:
        for r in read(Zs/'dev.gz'):
            name=r['name'];p=Zs/f'bound/{name}-full.gz'
            if not p.exists():continue
            full=read(p);strict=read(Zs/f'bound/{name}-strict.gz')
            a,b=full['cold'],strict['cold'];x,y=full['check'],strict['check']
            assert a['path']==b['path']and max(abs(a['estimate']-z['policy'])for z in [x,y])<1e-8 and not x['unresolved']and not y['unresolved']
            for q in b['cuts_sample'][:4]:
                row,w=certify(u,r,q)
                proof.append(dict(**row,contribution=w))
                rows.append(row)
            v=dict(id=name,full_picks=a['picks'],solo=a['solo'],contested=a['contested'],eligible=x['eligible'],share=x['eligible']/a['picks'],
                subtree_fraction=x['eligible_ns']/x['ns'],strict_picks=b['picks'],tests=b['tests'],hits=b['bound_hits'],removed=b['cuts'],affected=b['affected'],
                full_states=a['states'],strict_states=b['states'],fewer=a['states']-b['states'],full_edges=a['edges'],strict_edges=b['edges'],bound_ms=y['rule_ns']/1e6)
            for k,z in [('full',full),('strict',strict)]:
                n=len(z['reps']);v[k+'_ms']=sorted(z['reps'])[n//2]/1e6;v[k+'_cpu_ms']=z['time']['cpu']/n/1e6
            summary.append(v)
    finally:u.close()
    table(Ds/'STRICT.csv',summary);table(Ds/'CERT.csv',rows)
    puts('certificates.gz',proof)
    print(len(rows),min(v['net']for v in rows),rows[0])
if __name__=='__main__':main()
