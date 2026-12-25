from pilot import *
import gc
OUT=K/'results'
def file(i,a):return OUT/f'cert/{cell(i,a)}.gz'
def order():
    ids=[1,7,10,0,4,28,13,8,16,20,19,18,22,25,26,27]
    return [(i,a)for i in (0,1,2,3,4) for a in ids+[x for x in range(28)if x not in ids]if (a!=28 or i==0)and (i,a)!=(4,22)]
def depths(i,a):
    if i==7:return [6,14,17,20,23]
    if i==0 and a in (1,7,10,0,4,19,28):return [6,{1:7,7:7,10:10,0:8,4:9,19:9,28:8}[a],12,15,18]
    if i==4 and a==22:return [6,14,18,23,26]
    if i==4 and a in (19,18):return [6,14,18,22]
    if i in (3,4):return [6,10,14,17,20,24,28]
    return [6,9,12,15,18,22,26]
def generate(i,a):
    guard(12e9)
    groups=roots(i);layers=[];first={}
    z=None;old=None;closed=None
    for t in depths(i,a):
        if (720720*scale(a))**t*100000>=2**1536:break
        if old!=engine(a,t):
            if z:z.close()
            old=engine(a,t);z=DP(old)
        v=layer(z,i,a,t);layers.append(v)
        for k,(l,u,m) in v['v'].items():
            if l==u:first.setdefault(k,t)
        print('layer',cell(i,a),t,round(v['ns']/1e9,3),v['stats'][9],ok(v),now(),flush=True)
        if ok(v):closed=t;break
    if not closed:
        z.close();put(OUT/f'unresolved/{cell(i,a)}.gz',layers);return
    t=closed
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

if __name__=='__main__':
    import multiprocessing as mp
    if sys.argv[1]=='batch':
        todo=[x for x in order()if not file(*x).exists()and not (OUT/f'unresolved/{cell(*x)}.gz').exists()]
        with mp.Pool(int(sys.argv[2]),maxtasksperchild=4)as pool:pool.starmap(generate,todo,chunksize=1)
    else:
        for st in sys.argv[1:]:
            i,a=map(int,st.split(','))
            if not file(i,a).exists():generate(i,a);gc.collect()
