from public3 import *
def check(i,a):
    x=read(OUT/f'public/{cell(i,a)}.gz')
    assert x['proof']==hashfile(file(i,a))and x['gap']==hashfile(bestfile(i,a))
    states=x['states'];sz=len(states)
    assert len(set(raw(s)for s in states))==sz
    assert sum(F(w,n)for root,j,w,n in x['roots'])==1
    for k,(j,n,edges)in enumerate(x['deals']):
        assert k==j and sum(w for v,w in edges)==n and all(0<=v<sz and w>0 for v,w in edges)
    arcs=x['edges']
    for k,(j,s,p,c,n,edges)in enumerate(arcs):
        assert j==k and s<sz and p
        if edges:assert sum(w for v,w in edges)==n and all(-len(x['deals'])<=v<sz and w>0 for v,w in edges)
    for j,t in x['choice']:assert str(arcs[j][1])in x['optimal']
    for s,arm,actual in x['visited']:
        for j,(st,l,t,off)in enumerate(actual):
            ix,v,u,ql,qu=x['labels'][l];r=arcs[ix];assert r[1]==st and v==u and ql==qu
            if j+1==len(actual):continue
            child=actual[j+1][0]
            assert any(z==child if z>=0 else any(val==child for val,w in x['deals'][-1-z][2])for z,w in r[-1])
    return Counter(states=sz,optimal=len(x['optimal']),arcs=len(arcs),labels=len(x['labels']),chances=len(x['deals']),seen=sum(len(q)for s,arm,q in x['visited']))
if __name__=='__main__':
    gc.disable();c=Counter()
    for i,a in cases(True):
        c.update(check(i,a));gc.collect()
        if a==0:print(i,c,flush=True)
    assert c['seen']==79299
    print('all',c,now());put(K/'links.json',c)
