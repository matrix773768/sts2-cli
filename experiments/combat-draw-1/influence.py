"""Which part of the root integral moved the decision margin? Same menu, frozen policy."""
from lock import *
import re
def parts(a,b):
    before=a[5];after=b[5]
    assert a[:3]==b[:3] and len(before)<=len(after)
    old=0.;new=0.;rest=0.
    for u,v in zip(before,after):
        assert u[:4]==v[:4]and u[5:]==v[5:]
        old+=u[1]*(v[4]-u[4])
    gaps=a[6] if before else [(0.,1.,-1,a[2])]
    def inherit(l,r):
        for x,y,_,v in gaps:
            if x<=l+1e-13 and y>=r-1e-13:return v
        raise AssertionError((l,r))
    for l,p,_,_,v,*_ in after[len(before):]:
        new+=p*(v-inherit(l,l+p))
    for l,r,_,v in b[6]:
        rest+=(r-l)*(v-inherit(l,r))
    assert abs(old+new+rest-(b[3]-a[3]))<1e-8
    return old,new,rest
def run():
    locked();prices=table(DOC/'PRICES.csv');data=[]
    for r,_ in roots('confirm'):
        x=get('held/'+r['key']+'.gz')['arms']
        for lo,hi in [('archive','deep'),('archive','fast'),('fast','deep')]:
            u,v=x[lo]['s'],x[hi]['s']
            m,n=u['trace'][0][5],v['trace'][0][5]
            h,g=u['win'],v['win']
            p=[parts(a,b)for a,b in zip(m,n,strict=True)]
            def z(j):return next(q for q in prices if q['key']==r['key']and int(q['j'])==j)
            def normalize(q):
                # Only a text diagnostic. No inference of exchangeability.
                return re.sub(r'\(\d+\)>','>',q['path'])
            gap0=m[g][3]-m[h][3];gap1=n[g][3]-n[h][3]
            old,new,rest=[p[h][i]-p[g][i]for i in range(3)]
            assert abs(gap0-gap1-old-new-rest)<1e-8
            data.append(dict(key=r['key'],donor=r['donor'],cell=r['cell'],stage=r['stage'],prior=lo,next=hi,
                i=h,j=g,diff=int(h!=g),text_same=int(normalize(z(h))==normalize(z(g))),initial=gap0,final=gap1,
                prev_child=old,new_child=new,residual=rest,needs_residual=int(gap0-old-new>1e-9),
                was_unopened=int(not m[h][5]or not m[g][5]),paid=float(z(h)['paid'])-float(z(g)['paid']),
                saved=float(z(h)['score'])-float(z(g)['score'])))
    export('INFLUENCE.csv',data)
    q=[y for y in data if y['prior']=='archive'and y['next']=='deep'and y['diff']]
    info(len(q),Counter((z['text_same'],z['needs_residual'])for z in q),[sum(z[k]for z in q)for k in ('initial','final','prev_child','new_child','residual')])
if __name__=='__main__':run()
