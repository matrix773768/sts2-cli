from reader3 import *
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
                if k[0]in 'PR' and not dead(y):
                    rows,n=extra(a,x,b,y[-1],LET.index(k[0]))
                    v=c+sum(w*go(t,y,r,x1,en,bl) for x1,r,w in rows)/n
                else:v=c+go(t,y,b,x,en,bl)
            vals.append(v)
        return min(vals)
    y=go(t,g,b,h,e,d);go.cache_clear()
    return y
def reach(a):
    q=deque([deck(a)]);seen=set();bags=Counter();maxhits=0
    # Ignore enemy and permit further play after a lethal attack; this only enlarges support.
    @cache
    def play(h,b,e,n):
        nonlocal maxhits
        maxhits=max(n,maxhits);q.append(b)
        for j,x in enumerate(h):
            if not x or j==3:continue
            l=e-card(a,j)[0]
            if l<0:continue
            hh=change(h,j,-1)
            if j in (6,7):
                bags[sum(b)]+=1
                for h1,r,w in extra(a,hh,b,0,j)[0]:play(h1,r,l,n+1)
            else:play(hh,b,l,n)
    while q:
        b=q.popleft()
        if b in seen:continue
        seen.add(b)
        for h,r,w in draws(a,0,b)[0]:play(h,r,3,0)
    play.cache_clear()
    return dict(states=len(seen),support=sorted(bags),maxhits=maxhits)
def main():
    out={'reach':{str(a):reach(a)for a in (18,19,22)}}
    print(out,flush=True)
    rows=[];z=DP();r=Reverse()
    for a in [0,1,7,8,10,13,16,18,19,20,22,24,25,26,27,28]:
        g=roots(0)[0];values=[];t=2
        v=brute(a,t,g,deck(a))
        for mode in (1,2,3):values.append(z.call(mode,a,t,g)[:2])
        assert values[0]==values[1]==values[2]and str(v)==values[0][0]==r.cell(a,[g],t)['v'][rid(g)]
        rows.append([a,t,str(v)])
    speed=[]
    for i,a in [(0,7),(0,10),(0,19),(0,22),(0,25),(0,27),(4,19),(7,1)]:
        t=6 if i==0 else 3
        vals=[layer(z,i,a,t,m)for m in (1,3,2)]
        assert all({k:l[:2]for k,l in q['v'].items()}=={k:l[:2]for k,l in vals[0]['v'].items()}for q in vals)
        speed.append([i,a,t,vals]);print(i,a,t,[round(x['ns']/1e6,2)for x in vals],flush=True)
    z.close();r.close();out['brute']=rows;out['modes']=speed
    g=state(0,[58]);h=tuple(LET.count(x)*0 for x in LET)
    # Inflame x2. First power removed, second still in the live card pool.
    y,r,e,d,_=step(25,g,change(change(h,0,1),8,2),3,0,'F')
    assert active(25,y[-1])[8]==1
    y,r,e,d,_=step(25,y,r,e,d,'F')
    assert end(y,d)[1][0][-1]==6 and step(25,y,r,e,d,'S0')[0][1]==48
    y,r,e,d,_=step(27,g,change(h,9,2),3,0,'V')
    assert active(27,y[-1])[9]==1 and d==30
    y,r,e,d,_=step(27,y,r,3,0,'V');assert active(27,y[-1])[9]==0
    y,r,e,d,_=step(13,g,change(h,5,2),3,0,'I0');assert y[1]==53 and d==5
    assert boundary(18,state(0,[9]),change(h,6,2),change(h,0,1),3,0,['P0'])[1]==[]
    # Synthetic empty bag. A previous Pommel is in discard and the current one in play.
    x=change(change(Z,1,2),0,1)
    rows,n=extra(18,x,Z,0,6)
    assert n==8 and sum(w for u,r,w in rows if u[6])==1
    rejected=[]
    def reject(name,condition):
        if condition:raise AssertionError(name)
        rejected.append(name)
    reject('single consumed bit for two cards',active(27,2)==active(27,1))
    reject('clairvoyant choice',len(set([(g,deck(19))]*2))==2)
    reject('wrong carry',sum(deck(19))-10==2)
    reject('old denominator',27720%1287==0)
    reject('missing branch',sum(w for u,r,w in rows[:-1])==n)
    reject('fake equality',ok(dict(v={'g':['1','100000000000000000001/100000000000000000000','0']})))
    reject('redraw the in-play instance',sum(w for u,r,w in rows if u[6])==2)
    obj=read(file(0,10));vals=read(review(0,10))['reader']['v']
    for key in ['duplicate choice','omitted observation','wrong cost']:
        d=dict(obj,graph=obj['graph'][:]);row=d['graph'][0][:]
        if key=='duplicate choice':row[6]=['E'];d['graph'].append(row)
        if key=='omitted observation':d['graph'].pop()
        if key=='wrong cost':row[7]+=1;d['graph'][0]=row
        try:check_graph(d,vals)
        except (AssertionError,KeyError):rejected.append(key);continue
        raise AssertionError(key)
    out['negative']=rejected;print(rejected);put(OUT/'tests.json',out)
if __name__=='__main__':main()
