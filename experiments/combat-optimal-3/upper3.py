from cycles import *
def upper(doc):
    a=doc['a'];obs={}
    for t,g,b,h,e,d,act,c,l in doc['graph']:
        k=(tuple(g),tuple(b),tuple(h),e,d)
        assert t==0 and k not in obs
        obs[k]=(tuple(act),c,F(l))
    # Include pre-deal chance vertices for graph reachability.
    adj={};back=defaultdict(set);finish=[];reveal=0;values={}
    def opening(k):
        if k in values:return values[k]
        g,b,h,e,d=k
        assert h is None and e==3 and d==0
        rows,n=draws(a,g[-1],b)
        nxt=[((g,r,u,e,d),w)for u,r,w in rows]
        assert sum(w for x,w in nxt)==n
        values[k]=sum(w*obs[x][2]for x,w in nxt)/n
        adj[k]=set(x for x,w in nxt)
        return values[k]
    for k,(act,c,v)in obs.items():
        g,b,h,e,d=k
        cost,children,n,l=boundary(a,g,h,b,e,d,act)
        assert cost==c and l==len(act)and v>=0
        adj[k]=set();value=F(0)
        if not children:finish.append(k)
        else:
            assert sum(row[-1]for row in children)==n
            if not children[0][0]:reveal+=1
            for m,u,r,hh,ee,dd,w in children:
                x=(u,r,hh,ee,dd);adj[k].add(x)
                value+=w*(opening(x)if m else obs[x][2])
        assert value/n+c==v
    start=roots3(4,a)
    for k in start:
        r=rid(k[0]);assert str(opening(k))==doc['stationary'][r][0]
        for y in adj[k]:
            key=r+'/'+hand(y[2]);item=doc['op'][key]
            assert (tuple(item['pick']),item['c'],F(item['value']))==obs[y]
            assert {tuple(z[0])for z in item['menu']}==set(segments(a,y[0],y[2]))
            assert all(F(l)>=obs[y][2] and (u=='inf'or F(u)>=F(l))for p,c,l,u in item['menu'])
    def reach(L,starts):
        seen=set();q=list(starts)
        while q:
            k=q.pop()
            if k not in seen:seen.add(k);q.extend(L[k])
        return seen
    for k,xs in adj.items():
        for x in xs:back[x].add(k)
    assert reach(adj,start)==reach(back,finish)==set(adj)
    groups=scc(adj)
    return dict(witness=len(obs),reveals=reveal,vertices=len(adj),terminal=len(finish),cyclic=sorted(len(g)for g in groups if len(g)>1))
if __name__=='__main__':
    f=file(4,22);st=tick();out=upper(read(f));out.update(elapsed(st));out['sha']=hashfile(f)
    put(OUT/'upper.json',out);print(out,flush=True)
