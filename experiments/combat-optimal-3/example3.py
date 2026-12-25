"""Recalculate the conditional choices in CASES, including undrawn branches."""
from tables3 import *
def main():
    assert __debug__
    g=state(0,[59])
    for a in (7,10,13,16,19,20,27,28):
        samples=[x for x in read(bestfile(0,a))if x['master']==3329545]
        assert len(samples)==2 and samples[0]['digest']==samples[1]['digest']
        p=samples[0]['log'][0]
        enemy,h,b,e,d=map_if_lists(p['start'])
        assert enemy==g
        q=Query(0,a,12)
        try:
            def quote(s):
                value,up,path,c,menu=q.q(*s)
                assert value==up and not any(l==value<u for _,l,u in menu.values())
                return value,sorted(show(k)for k,(_,l,u) in menu.items() if u==value),menu
            v,best,offers=quote((g,h,b,e,d))
            _,l,u=offers[tuple(p['act'])]
            assert l==u and v==F(p['value'])and l-v==F(p['lo'])and best==sorted(map(show,p['ties']))
            print(a,hand(h),show(p['act']),best,round(float(v),4),'cost',l-v)
            if a!=19:continue
            c,edges,n,stop=boundary(a,g,h,b,e,d,['R'])
            assert c==0 and n==8 and stop==1 and best==['R']
            total=F(0)
            for shift,y,r,hh,en,bl,w in edges:
                assert shift==0
                val,ties,m=quote((y,hh,r,en,bl))
                card=hand(sub(b,r));total+=val*w/n
                _,lo,hi=m['B0','E']
                assert lo==hi
                print('draw',card,w,n,ties,val,'extra cost Bash',float(lo-val))
            assert total==v
        finally:q.close()
    m=0
    for i,a in cases(True):
        for row in read(bestfile(i,a)):
            for p in row['log']:
                assert p['resolved'] and not p['unknown']
                assert (p['act']in p['ties'])==(F(p['lo'])==0)
                m+=1
    assert m==79299
    print('complete classifications',m)
def map_if_lists(row):
    return [tuple(x)if isinstance(x,list)else x for x in row]
if __name__=='__main__':main()
