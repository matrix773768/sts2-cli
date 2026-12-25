from reader3 import *
import sys
from collections import deque
sys.setrecursionlimit(15000)
def split(a,k,act):
    g,b,h,e,d=k
    if h is None:
        xs,n=draws(a,g[-1],b)
        return 0,[((g,r,u,3,0),p)for u,r,p in xs],n
    c,xs,n,j=boundary(a,g,h,b,e,d,act)
    assert j==len(act)
    return c,[((y,r,u,m,l),w)for _,y,r,u,m,l,w in xs],n
def scc(adj):
    t={};active={};q=[];low={};groups=[]
    def visit(k):
        t[k]=low[k]=len(t);active[k]=True;q.append(k)
        for j in adj[k]:
            if j not in t:
                visit(j);low[k]=min(low[k],low[j])
            elif active[j]:low[k]=min(low[k],t[j])
        if low[k]==t[k]:
            g=[]
            while True:
                j=q.pop();active[j]=False;g.append(j)
                if j==k:break
            groups.append(g)
    for k in adj:
        if k not in t:visit(k)
    return groups
def roots3(i,a):return [(g,deck(a),None,3,0)for g in roots(i)]
def build(z,i,a,t,initial):
    q=deque(initial);data={};ts=time.monotonic()
    while q:
        k=q.popleft()
        if k in data:continue
        g,b,h,e,d=k
        l,u,_,path,c,_,menu,_=z.call(0,a,t,g,b,h,e,d)
        if l==u:data[k]=(F(l),path,[]);continue
        assert u!='inf',(k,l,u)
        actions=[]
        if h is None:
            candidates=[((),None,None)]
        else:
            l0,u0,m,_,_,_,menu,_=z.call(0,a,t,g,b,h,e,d,True)
            assert (l,u)==(l0,u0)and set(menu)==set(segments(a,g,h,e,d))
            candidates=[(r,x,y)for r,(c,x,y)in menu.items()if F(x)<=F(u)]
        for act,x,y in candidates:
            if x==y and x is not None:
                actions.append((act,F(x),[],1));continue
            cost,edges,den=split(a,k,act)
            actions.append((act,F(cost),edges,den))
            for child,_ in edges:
                if child not in data:q.append(child)
        data[k]=(None,path,actions)
        if len(data)%20000==0:print(len(data),len(q),round(time.monotonic()-ts,1),flush=True)
    return data
def parts(data):
    return scc({k:set(y for _,_,edges,n in item[2]for y,w in edges if data[y][0]is None)for k,item in data.items()if item[0]is None})
if __name__=='__main__':
    import pickle
    a=22;i=4;t=int(sys.argv[1]);z=DP(engine(a,t))
    v=layer(z,i,a,t);print(v['ns'],v['stats'],flush=True)
    data=build(z,i,a,t,roots3(i,a))
    print('nodes',len(data),meter(z.p),flush=True);z.close()
    parts0=parts(data);print(len(parts0),Counter(len(y)for y in parts0).most_common(12),max(map(len,parts0)),flush=True)
    put(K/f'pilot/scc-{t}.gz',pickle.dumps(data,protocol=5))
