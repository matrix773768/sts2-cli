"""Independent forward accounting and a Bellman residual on the actual strategy DAG."""
from finish2 import *
def visit(v,name='on'):
    z=v['body'];root,fee=v['root'][name]
    p=[Q(0)for _ in z];p[root]=Q(1)
    depth=[-1]*len(z);depth[root]=0
    parent={}
    final=Q(0);total=Q(0);n=0
    for k in range(len(z)-1,-1,-1):
        if not p[k]:continue
        x=z[k];n+=1
        total+=p[k]*x['bill']
        assert x['terminal']+sum(w for w,j in x['kids'])==x['den']
        final+=p[k]*x['terminal']/x['den']
        for w,j in x['kids']:
            assert j<k and w>0
            depth[j]=max(depth[j],depth[k]+x['turn'])
            parent[j]=k
            p[j]+=p[k]*w/x['den']
    assert final==1 and total==Q(fee)
    return p,depth,parent,n
def closeout(folder='finish'):
    tables=[]
    for f in sorted((OUT/folder).glob('*.gz')):
        v=get(f);z=v['body'];k=v['rank']
        ref=Q(306137,89100)if k=='30210'else Q(1957,196)
        assert v['status']=='done'
        for name,(i,fee)in v['root'].items():
            p,d,par,n=visit(v,name)
            q=Q(fee)
            assert q>=ref
            w=[];a=i
            while True:
                x=z[a];w.extend(x['command'])
                if x['draw'] or x['turn']or not x['kids']:break
                a=x['kids'][0][1]
            tables.append(dict(rank=k,build=v['build'],method=v['controller'],lock=name,exact=fee,paid=float(q),delta=float(q-ref),regret=str(q-ref),
               actions=' '.join(map(str,w)),states=n,turns=max(d)+1,reach_min=str(min(x for x in p if x))))
    table(folder.upper()+'-EXACT.csv',tables)
def explain(a='G'):
    v=get(f'finish/30210-{a}.gz');z=v['body'];p,d,parent,n=visit(v)
    target=Q(v['root']['on'][1])-Q(306137,89100)
    g=adapt(oldrows()['30210']);cache={}
    def solve(i):
        if i in cache:return cache[i]
        if Q(z[i]['q'])==0:return Q(0)
        t=max(1,5-d[i]);s=tuple(z[i]['s'])
        for horizon in range(1,t+1):
            b=m.solve(g,s,horizon,cap=120000,limit=4000000)
            if b.get('up')not in (None,'inf') and b['lo']==b['up']:
                cache[i]=Q(b['lo'])
                return cache[i]
        return None
    gaps=[];total=Q(0)
    with lifted()as m:
        for i in sorted(range(len(z)),key=lambda i:(-d[i],i)):
            if p[i]==0 or Q(z[i]['q'])==0:continue
            y=solve(i)
            if y is None or y==Q(z[i]['q']):continue
            x=z[i];values=[solve(j)for w,j in x['kids']]
            if None in values:continue
            gap=x['bill']+sum(w*q for (w,j),q in zip(x['kids'],values))/x['den']-y
            assert gap>=0
            if gap>0:
                y=i;path=[i]
                while y in parent:y=parent[y];path.append(y)
                print(i,d[i],str(p[i]),str(gap),str(gap*p[i]),[(z[j]['command'],z[j]['bill'])for j in path[::-1]])
                gaps.append(dict(index=i,p=str(p[i]),local=str(gap),root=str(gap*p[i]),path=path[::-1]))
                total+=gap*p[i]
                if total==target:break
    print('target',str(target),'located',str(total),len(cache))
    save('compare/gaps'+a+'.json',dict(method=a,gaps=gaps,account=str(total),target=str(target),solved={str(k):str(q)for k,q in cache.items()}))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
