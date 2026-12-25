from stationary import *
def main():
    i,a,t=4,22,10;g0=roots(i)[0]
    z=DP(engine(a,t));st=tick(z.p);q=layer(z,i,a,t)
    policy={(tuple(g),tuple(b),tuple(h)if h is not None else None,e,d):(tuple(act),v)for g,b,h,e,d,act,v in read(OUT/'strategy.gz')}
    graph,op,links=construct(z,policy,load_data())
    finish(z,policy,graph,op,links,st)
def construct(z,policy,data):
    i,a,t=4,22,10
    vals={k:F(v)for k,(_,v)in policy.items()}
    graph=[];seen=set();op={};links=0
    todo=deque(roots3(i,a))
    while todo:
        k=todo.popleft()
        if k in seen:continue
        seen.add(k);g,b,h,e,d=k
        if h is None:
            for hh,r,w in draws(a,0,b)[0]:todo.append((g,r,hh,3,0))
            continue
        first=g in roots(i)and plus(b,h)==deck(a)and e==3
        if k in policy:act,v=policy[k]
        else:
            l,u,m,act,*_=z.call(0,a,t,g,b,h,e,d)
            assert l==u,(k,l,u);v=l
        cost,edges,den=split(a,k,act);links+=len(edges)
        graph.append((0,g,b,h,e,d,act,cost,v))
        if first:
            rows=z.call(0,a,t,g,b,h,3,0,True)[6]
            assert set(rows)==set(segments(a,g,h))
            updates={row[0]:str(at(row,vals))for row in data.get(k,(0,0,[]))[2]}
            menu=[(path,pay,updates.get(path,l),updates.get(path,u))for path,(pay,l,u)in rows.items()]
            assert all(F(l)>=F(v) for _,_,l,u in menu)
            op[rid(g)+'/'+hand(h)]=dict(value=v,pick=act,c=cost,menu=menu)
        for child,w in edges:todo.append(child)
        if len(graph)%50000==0:print('graph',len(graph),len(todo),meter(z.p),flush=True)
    assert len(op)==len(roots(i))*len(draws(a,0,deck(a))[0])
    return graph,op,links
def finish(z,policy,graph,op,links,st):
    i,a=4,22
    build=elapsed(st,z.p);z.close()
    ls=[v for d in ['difficult','expand']for v in read(K/f'pilot/{d}/4-22-1.json')]
    vv={rid(g):[policy[k][1],policy[k][1],'0']for k in roots3(i,a)for g in [k[0]]}
    for row in ls:
        for key,(l,u,m)in row['v'].items():assert F(l)<=F(vv[key][0])<=F(u)
    doc=dict(lock=hashfile(K/'lock.json'),i=i,a=a,first={k:0 for k in vv},t=0,layers=ls,graph=graph,op=op,build=build,stationary=vv)
    put(file(i,a),doc)
    print('saved',len(graph),links,build,flush=True)
if __name__=='__main__':main()
