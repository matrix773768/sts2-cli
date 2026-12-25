from reader2 import *
from collections import deque
def brute(a,t,g,b,h=None,e=3,d=0):
    @cache
    def go(t,g,b,h=None,e=3,d=0):
        if dead(g):return F(0)
        if not t:return F(0)
        if h is None:
            rows,n=draws(a,g[-1],b)
            return sum(w*go(t,g,r,x) for x,r,w in rows)/n
        vals=[]
        for k in legal(a,g,h,e):
            if k=='E':
                c,ys=end(g,d)
                v=c+sum(go(t-1,y,b) for y in ys)/len(ys)
            else:
                y,x,en,bl,c=step(a,g,h,e,d,k)
                if k.startswith('A') and a in (9,10) and not dead(y):
                    rows,n=extra(a,x,b)
                    v=c+sum(w*go(t,y,r,x1,en,bl) for x1,r,w in rows)/n
                else:v=c+go(t,y,b,x,en,bl)
            vals.append(v)
        return min(vals)
    y=go(t,g,b,h,e,d);go.cache_clear()
    return y
def reachable(a):
    seen=set();q=deque([deck(a)]);rem=Counter()
    while q:
        b=q.popleft()
        if b in seen:continue
        seen.add(b)
        for h,r,w in draws(a,False,b)[0]:
            q.append(r)
            if h[4]:
                rem[sum(r)]+=1
                assert sum(r)>0
                for _,rr,_ in extra(a,change(h,4,-1),r)[0]:q.append(rr)
    return len(seen),rem
def unit():
    z=DP();rows=[]
    for i,a in [(0,x)for x in range(13)]+[(4,9),(5,1),(6,2),(7,0)]:
        g=roots(i)[0];b=deck(a);t=3 if a in (0,4,6) and i==0 else 2
        val=brute(a,t,g,b)
        x,y=[z.call(m,a,t,g,b)for m in (1,2)]
        assert F(x[0])==val and x[:2]==y[:2]
        rows.append([cell(i,a),t,str(val)])
    z.close()
    bags=reachable(9);assert reachable(10)==bags
    hand0=(1,2,0,0,0)
    pool,n=extra(9,hand0,Z)
    assert n==7 and all(plus(sub(h,hand0),r)==(4,2,1,0,0)for h,r,w in pool)
    g=state(0,[58]);h=(1,0,0,0,1)
    y,r,e,d,_=step(11,g,h,3,0,'A')
    assert y[-1] and end(y,d)[1][0][-1] and step(11,y,r,e,d,'S0')[0][1]==50
    assert step(12,g,h,3,0,'A')[0][-1]and active(12,1)[-1]==0
    assert step(8,g,h,3,0,'A0')[0][1]==53 and step(8,g,h,3,0,'A0')[3]==5
    assert boundary(9,state(0,[9]),h,(1,0,0,0,0),3,0,['A0'])[1]==[]
    assert step(1,state(5,[8,0],1),h,3,0,'A0')[-1]==2
    assert end(state(6,[27,0]),0)[1][0][6]==5
    return dict(brute=rows,bags=bags)
def negatives():
    rejected=[]
    def test(label,check):
        try:check()
        except (AssertionError,KeyError):rejected.append(label);return
        raise AssertionError('accepted '+label)
    def eq(x,y):assert x==y
    test('upgraded merged',lambda:eq(deck(1),deck(0)))
    b=(1,0,0,0,0)
    def cross():
        for h,r,w in draws(0,False,b)[0]:
            eq(plus(h,r),plus(active(0,0),b))
    test('duplicate old remainder',cross)
    doc=read(file(0,9));v=read(review(0,9))['reader']['v']
    doc['graph'].append(doc['graph'][0][:6]+[['E'],6,'0'])
    test('two choices before seeing draw',lambda:check_graph(doc,v))
    test('old denominator',lambda:eq(924%draws(9,False,deck(9))[1],0))
    doc=read(file(0,0));v=read(review(0,0))['reader']['v']
    ob=doc['op']['0.59.0/SDDDB'];ob['menu']=[row for row in ob['menu']if row[0]!=ob['pick']]
    test('lost optimum',lambda:check_graph(doc,v))
    test('nonzero interval',lambda:eq(ok(dict(v={'a':['1','1000000000000000001/1000000000000000000','0']})),True))
    return rejected
if __name__=='__main__':
    data=unit();data['negative']=negatives()
    print(data);put(OUT/'tests.json',data)
