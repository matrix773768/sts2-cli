from rules2 import *
OUT=K/'results'
def file(i,a):return OUT/f'cert/{cell(i,a)}.gz'
def engine(a,t):return 'k2' if (a in (9,10) and t>=16)or t>=30 else 'k1'
def generate(i,a):
    groups=roots(i);layers=[];first={}
    z=None;old=None;closed=None
    for t in range(1,34):
        if old!=engine(a,t):
            if z:z.close()
            old=engine(a,t);z=DP(old)
        v=layer(z,i,a,t)
        layers.append(v)
        for k,(l,u,m) in v['v'].items():
            if l==u:first.setdefault(k,t)
        if ok(v)and not closed:closed=t
        if closed and t>=6:break
    if not closed:
        put(OUT/f'unresolved/{cell(i,a)}.gz',layers);return
    t=closed
    if layers[-1]['t']!=t:layer(z,i,a,t)
    start=tick(z.p);op={};graph=[];seen=set()
    def visit(t,g,b,h=None,e=3,d=0,root=False):
        assert t>0
        key=t,g,b,h,e,d
        if key in seen:return
        seen.add(key)
        if h is None:
            for hh,r,p in draws(a,g[-1],b)[0]:visit(t,g,r,hh,3,0,root)
            return
        l,u,m,path,c,stats,options,bits=z.call(0,a,t,g,b,h,e,d,root)
        assert path and l==u and m=='0'
        graph.append((t,g,b,h,e,d,path,c,l))
        if root:
            assert set(options)==set(segments(a,g,h))
            op[rid(g)+'/'+hand(h)]=dict(value=l,pick=path,c=c,menu=[(p,*v)for p,v in options.items()])
        p,ns,n,ln=boundary(a,g,h,b,e,d,path)
        assert p==c and len(path)==ln
        for j,y,r,h2,k,m,w in ns:visit(t-j,y,r,h2,k,m)
    for g in groups:visit(t,g,deck(a),root=True)
    build=elapsed(start,z.p)
    assert len(op)==len(groups)*len(draws(a,0,deck(a))[0])
    z.close()
    obj=dict(lock=hashfile(K/'lock.json'),i=i,a=a,first=first,t=t,layers=layers,graph=graph,op=op,build=build)
    put(file(i,a),obj)
    print(cell(i,a),t,len(graph),round(sum(x['ns']for x in layers)/1e9,2),round(build['wall']/1e9,2),now(),flush=True)
def run(idx,n):
    l=sorted(cases(),key=lambda x:(0 if x[0]==0 else 1 if x[0]==7 else 2 if x[0]in (4,6)else 3,x[1],x[0]))
    for j,(i,a)in enumerate(l):
        if j%n==idx and not file(i,a).exists():generate(i,a)
if __name__=='__main__':run(*map(int,sys.argv[1:]))
