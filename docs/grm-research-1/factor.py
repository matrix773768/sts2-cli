"""Induction of reusable string contexts from unaligned demonstrations.
Input symbols and emitted words are opaque. Binary splits are learned, not specified by role."""
from collections import defaultdict,Counter
from itertools import combinations
from functools import lru_cache
from induce import *
def replace(seq,phrase,tok):
    out=[];i=0
    while i<len(seq):
        if seq[i:i+len(phrase)]==phrase:out.append(tok);i+=len(phrase)
        else:out.append(seq[i]);i+=1
    return tuple(out)
def fill(seq,word,tok):
    return tuple(x for i in seq for x in (word if i==tok else (i,)))
def invert(seq,ctx,tok):
    count=ctx.count(tok)
    n,r=divmod(len(seq)-len(ctx)+count,count)
    if r or n<1:return
    k=ctx.index(tok);w=seq[k:k+n]
    if fill(ctx,w,tok)==seq:return w
def candidates(data,A,B,tok):
    # initialize one compact edge then enforce equality across the full incidence graph
    edges=defaultdict(dict);by_y=defaultdict(dict)
    for x,v in data.items():
        a=tuple(x[k] for k in A);b=tuple(x[k] for k in B)
        edges[a][b]=v;by_y[b][a]=v
    if len(edges)<2 or len(by_y)<2:return
    a0,b0=min(((a,b)for a,y in edges.items()for b in y),key=lambda ab:(len(edges[ab[0]][ab[1]]),-len(edges[ab[0]])-len(by_y[ab[1]]),ab))
    for segment in sorted(substr(edges[a0][b0]),key=lambda v:(len(v),v)):
        words={a0:segment};frames={}
        stack=[(0,a0)];ok=True
        while stack and ok:
            kind,i=stack.pop()
            if kind==0:
                for j,code in edges[i].items():
                    frame=replace(code,words[i],tok)
                    if tok not in frame or (j in frames and frames[j]!=frame):
                        ok=False;break
                    if j not in frames:frames[j]=frame;stack.append((1,j))
            else:
                for j,code in by_y[i].items():
                    word=invert(code,frames[i],tok)
                    if not word or (j in words and word!=words[j]):
                        ok=False;break
                    if j not in words:words[j]=word;stack.append((0,j))
        if ok and len(words)==len(edges) and len(frames)==len(by_y):
            yield words,frames
def project(k,I):return tuple(k[i]for i in I)
def best_table(table,depth=0,method='full'):
    items=sorted(table.items())
    dims=len(items[0][0])
    price=sum(len(w)+dims for k,w in items)
    winner=(price,dict(leaf=items))
    if method=='table':return winner
    tok=-10-depth
    for size in range(1,dims):
        for I in combinations(range(dims),size):
            J=tuple(i for i in range(dims)if i not in I)
            for a,b in candidates(table,I,J,tok):
                x,l=best_table(a,depth+1,method)
                y,r=best_table(b,depth+1,method)
                cost=x+y+2+dims
                if cost<winner[0]:winner=(cost,dict(left=l,right=r,I=I,J=J,hole=tok))
    return winner
def infer(tree,x,miss=None):
    if 'leaf' in tree:
        best=min(tree['leaf'],key=lambda z:(sum(a!=b for a,b in zip(z[0],x)),tuple(z[0])))
        if miss is not None and tuple(best[0])!=tuple(x):miss.append(tuple(x))
        return tuple(best[1])
    val=infer(tree['left'],project(x,tree['I']),miss)
    frame=infer(tree['right'],project(x,tree['J']),miss)
    return fill(frame,val,tree['hole'])
def scheme(t,D):
    if 'leaf' in t:return (''.join(map(str,D)),len(t['leaf']))
    return [scheme(t['left'],project(D,t['I'])),scheme(t['right'],project(D,t['J']))]
def learn(rows,method='full',prior=None):
    keys=lexicon(rows) if prior is None else prior
    sig=defaultdict(lambda:defaultdict(Counter))
    for q,s,v in rows:
        for i,k in enumerate(q[3:]):sig[i][k][int(v[0]==LOOK)]+=1
    axis=min(sig,key=lambda i:(sum(min(ct[0],ct[1])for ct in sig[i].values()),len(sig[i]),i))
    look=sorted(k for k,ct in sig[axis].items() if ct[1]>ct[0])
    groups=defaultdict(Counter)
    for q,s,v in rows:
        u=list(q[3:])
        u[axis]=u[axis]*3+(s if u[axis]in look else 2)
        groups[tuple(u)][compress(keys,q,v[1:] if v[0]==LOOK else v)]+=1
    table={k:ct.most_common(1)[0][0]for k,ct in groups.items()}
    price,tree=best_table(table,method=method)
    for x,code in table.items():assert infer(tree,x)==code
    return dict(axis=axis,look=look,keys=sorted(keys.items()),tree=tree,price=price,seen=len(table),conflict=sum(len(ct)>1 for ct in groups.values()),scheme=scheme(tree,range(4)))
class Controller:
    def __init__(self,model):
        self.model=model
        self.keys={k:tuple(v)for k,v in model['keys']}
    def skeleton(self,q,s,miss=None):
        m=self.model
        u=list(q[3:]);i=m['axis'];on=u[i] in m['look']
        if on and s==2:return (LOOK,)
        u[i]=u[i]*3+(s if on else 2)
        return ((LOOK,) if on else ())+infer(m['tree'],u,miss)
    def generate(self,qs,signals):
        return [expand(self.keys,q,self.skeleton(q,s)) for q,s in zip(qs,signals)]
