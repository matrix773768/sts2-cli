"""Recompute interval masses, root prices and effective depth in Python.
Uses only logged child intervals, cost-inclusive endpoints and child choices.
"""
from cost9 import *
from copy import deepcopy
NIL=(1<<64)-1
def treeproof(s):
    t=s['trace'];parents=Counter();ns=Counter()
    assert t and len(t)==s['nodes']and t[0][2]==1.0 and t[0][1]==0
    def depth(i,j,level,cross,reach):
        turn,d,r,legal,win,menu=t[i];path,tip,base,now,net,kids,gaps=menu[j]
        out=[0.]*15
        def terminal(m):
            out[8]+=m
            for k in range(level,3):out[12+k]+=m
        if not kids:
            if tip=='terminal':terminal(reach)
            else:out[9]+=reach
        for a,b,owner,quote in gaps:out[10]+=(b-a)*reach
        for lo,p,k,*_ in kids:
            m=p*reach
            if k==NIL:terminal(m);continue
            v=t[k];free=len(v[5])>1 and v[3]>1;change=free and v[0]>t[0][0]
            if free:out[level]+=m
            if change and not cross:out[7]+=m
            sub=depth(k,v[4],level+free,cross or change,m)
            for z,y in enumerate(sub):out[z]+=y
        return out
    va={}
    for i in reversed(range(len(t))):
        turn,d,r,legal,win,menu=t[i]
        assert r>0 and turn>=t[0][0] and legal>0 and len(menu)>0
        assert d<=s['cap'] and 0<=win<len(menu)
        ns['nodes']+=1
        if i and legal>1 and len(menu)>1:ns['rechoices']+=1
        orig=[];cur=[]
        for j,(seq,tip,base,now,(payment,risk),kids,gaps)in enumerate(menu):
            ns['actions']+=1
            assert seq and max(seq[:1])<legal and 0<=risk<=1 and payment>=0
            if i==0:assert s['prices'][j]==[seq,base,now,tip]
            if not kids:
                assert not gaps;val=base
            else:
                assert tip!='terminal'
                spans=[];add=[]
                for k,(lo,p,node,first,y,way,borrow,paid) in enumerate(kids):
                    ns['kids']+=1;ns['primitive']+=len(way);ns['generic']+=bool(borrow)
                    ns['below1pct']+=p<.01
                    ns['unselected']+=j!=win
                    assert p>0
                    left=0.;prob=1.
                    for low,high,n in way:
                        assert n==1<<53 and 0<=low<high<=n
                        left+=prob*low/n;prob*=(high-low)/n
                    close(lo,left);close(p,prob)
                    spans.append((lo,lo+p))
                    if node==NIL:
                        close(first,y);cost=y
                        assert min(abs(cost-paid),abs(cost-paid-155))<1e-7
                        ns['terminals']+=1
                    else:
                        assert i<node<len(t)and t[node][1]==d+1
                        close(t[node][2],p*r)
                        parents[node]+=1
                        static,cost=va[node]
                        close(first,static);close(y,cost)
                        ns['updated_children']+=abs(y-first)>1e-8
                    add.append(p*cost)
                for a,b,owner,v in gaps:
                    assert 0<=owner<len(kids)and b>a
                    close(kids[owner][3],v)
                    spans.append((a,b));add.append((b-a)*kids[owner][3]);ns['groups']+=1
                right=0.
                for lo,hi in sorted(spans):
                    close(right,lo);right=hi
                close(right,1.)
                val=math.fsum(add);ns['opened']+=1
            close(val,now);cur.append(val);orig.append(base)
        j=pick(cur)
        if j!=win:close(cur[j],cur[win])
        va[i]=(orig[pick(orig)],cur[win])
    assert len(parents)==len(t)-1 and all(n==1 for n in parents.values())
    assert s['free']==ns['rechoices']and s['work']['opens']==ns['opened']
    assert s['win']==t[0][4]
    for j,observed in zip(sorted(range(len(t[0][5])),key=lambda k:t[0][5][k][3])[:2],s['mass'],strict=True):
        z=depth(0,j,0,False,1.)
        for a,b in zip(z,observed,strict=True):close(a,b)
        ns['D2']+=z[1]>0
    return ns
def inject(s):
    def bad(q):
        try:treeproof(q)
        except AssertionError:return True
        raise AssertionError('falsification accepted')
    failures=[]
    x=deepcopy(s)
    a=next(a for r in x['trace']for a in r[5] if a[5]);a[5][0][1]*=.75
    assert bad(x);failures.append('weight')
    x=deepcopy(s);a=next(a for r in x['trace']for a in r[5] if a[5]);a[5][0][4]+=10
    assert bad(x);failures.append('backprop')
    x=deepcopy(s);a=next(a for r in x['trace']for a in r[5] if a[6]);a[6][0][3]+=2
    assert bad(x);failures.append('residual')
    x=deepcopy(s);x['mass'][0][0]+=.001
    assert bad(x);failures.append('depth')
    return failures
def selection(tag):
    rows=[x for i,x in collection(tag) if x['arms']['E']['status']=='FULL']
    names=defaultdict(list)
    def include(r,why):names[r['slot']].append(why)
    for cell in CELLS:
        c=[r for r in rows if r['cell']==cell]
        for r in c[:2]:include(r,'first')
        for k,cond in [('death',lambda u:not u['won']),('drink',lambda u:u['drink'] and u['work']['back']),('deep',lambda u:any(m[1]>.01 for m in u['mass'].values()))]:
            r=next((r for r in c if cond(r['arms']['E'])),None)
            if r:include(r,k)
    for a in ['P','U','D','S']:
        def margin(r):
            u=r['arms']['E'];v=r['arms'][a]
            return int(u['won'])-int(v['won']),u['settled']-v['settled']
        v=[r for r in rows if r['arms'].get(a,{}).get('status')=='FULL']
        include(max(v,key=margin),'best-'+a)
        include(min(v,key=margin),'worst-'+a)
    frogs=[r for r in rows if r['enc']=='PHROG_PARASITE_ELITE']
    for r in frogs[:2]:include(r,'phase')
    for r in rows:
        u=r['arms']['E']
        if u['audit']!='recursive':include(r,'exception')
        if not u['work']['g']and not any('no-bridge' in k for k in names.values()):include(r,'no-bridge')
    return names
def verify(tag):
    cfg=locked(tag)['arms']['E'];names=selection(tag)
    bun=bundle();summary={};records={};counts=Counter();bad=[]
    with closing(Tree(tag))as host:
        for it in base(tag):
            k=it['slot']
            if k not in names:continue
            p=OUT/f'review/{tag}/trees/{k}.gz'
            q=request(it,bun)
            if not p.exists():
                y=host.ask(**q,**cfg,trace=True,inspect=True,audit_salt=104729+it['n'])
                save(p.relative_to(OUT),orjson.dumps(y))
            y=read(p)
            x=get(f'{tag}/fixed/E/{k}.gz')['result']
            w=check_again(x,y,False)
            for r in y['rows']:
                if not r['s']:continue
                u=r['s'];v=treeproof(u);w.update(v)
                if not bad and v['groups']:bad=inject(u)
            counts.update(w)
            summary[k]=dict(reasons=names[k],checks=w,sha=digest(p))
            if len(summary)%8==0:info('tree proof',len(summary))
    assert all(counts[a]>0 for a in ('below1pct','generic','unselected','D2','updated_children'))and bad
    exclusive(OUT/f'review/{tag}/trees.json',dict(summary=summary,counts=counts,negative=bad))
    info('trees',len(summary),counts,bad)
if __name__=='__main__':verify(sys.argv[1])
