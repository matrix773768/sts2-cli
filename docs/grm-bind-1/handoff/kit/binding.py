"""GRM-BIND-1. Pure controller. No imports of worlds, answers or teacher.
Functions under source comments are reused from matrix773768/sts2-cli
9817c97b docs/grm-research-1. GRM-5 operand arities and transport are new.
"""
from collections import Counter, defaultdict
from itertools import combinations


# induce.py
def substr(seq):
    return {seq[i:j] for i in range(len(seq)) for j in range(i+1,len(seq)+1)}
def compress(keys,q,c):
    sub=[(keys[k],i)for i,k in enumerate(q[:3]) if k in keys]
    sub.sort(key=lambda z:-len(z[0]))
    words=[];j=0
    while j<len(c):
        for p,i in sub:
            if tuple(c[j:j+len(p)])==p:
                words.append(ROLE[i]);j+=len(p);break
        else:words.append(c[j]);j+=1
    return tuple(words)
def expand(keys,q,control):
    words=[]
    for k in control:
        if k in ROLE:
            leaf=keys.get(q[k-NUM])
            if leaf is None:return (NUM+10,)
            words.extend(leaf)
        else:words.append(k)
    return tuple(words)

# factor.py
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

# assoc.py
def association(examples,rule='f1'):
    n=Counter();u=Counter()
    both=defaultdict(Counter)
    for q,bit,c in examples:
        v=phrases(c)
        u.update(v)
        for k in q[:3]:
            if k>=0:n[k]+=1;both[k].update(v)
    keys={}
    for k,hist in both.items():
        def value(v):
            p=hist[v];precision=p/u[v]
            score=2*p/(n[k]+u[v]) if rule=='f1' else precision
            return (-score,-precision,-p,-len(v),v)
        if hist:keys[k]=min(hist,key=value)
    return keys

# Opcode numbers of docs/grm-5/machine.py. No target index maps to a formula.
NUM = 1000
ROLE = (NUM, NUM+1, NUM+2)
def canon(code):
    z=list(code)
    for i in range(2,len(z)):
        if z[i] in (16,17) and 0<=z[i-1]<z[i-2]<10:
            z[i-1],z[i-2]=z[i-2],z[i-1]
    return tuple(z)

def phrases(c):
    # Only complete single-output postfix subtrees. Same reset at stack shuffles.
    stack=[]; out=set()
    for i,a in enumerate(c):
        if a in LEAVES: j=i
        elif a in UNARY and stack: j=stack.pop()
        elif a in BINARY and len(stack)>1: stack.pop(); j=stack.pop()
        else:
            stack.clear()
            continue
        stack.append(j); out.add(c[j:i+1])
    return out

def signature(q):
    g,r,slot,s,t,e,o,d,b=map(int,q)
    return g,r,o,d,int(slot>=0)

def fields(sig,mode):
    g,r,o,d,focus=sig
    name=g if mode=='B0' else (g,focus,o)
    # stable opaque symbol for original association routine
    return name,(r,o,d)

def majority(c):
    return min(c,key=lambda k:(-c[k],k))

class Binder:
    def __init__(self,rows,mode='B0'):
        if mode not in ('B0','BF','BC','T'): raise ValueError(mode)
        self.mode=mode
        data=[(signature(q),canon(c)) for q,c in rows]
        if not data: raise ValueError('no demonstrations')
        table=defaultdict(Counter)
        for sig,c in data: table[sig][c]+=1
        exact={sig:majority(ct) for sig,ct in table.items()}
        self.exceptions={}
        self.conflicts=0
        if mode=='T':
            _,self.tree=best_table(exact,method='table')
            return
        self.ids={k:i for i,k in enumerate(sorted(set(fields(sig,mode)[0] for sig in table)))}
        def repr_one(sig):
            name,control=fields(sig,mode)
            return (self.ids[name],-1,-1)+control
        z=[(repr_one(sig),0,c) for sig,c in data]
        self.words=association(z)
        ctx=defaultdict(Counter)
        for s,_,c in z: ctx[s[3:]][compress(self.words,s,c)]+=1
        self.conflicts=sum(len(ct)>1 for ct in ctx.values())
        _,self.tree=best_table({k:majority(ct) for k,ct in ctx.items()})
        if mode=='BC':
            for sig,c in exact.items():
                if self._generate(sig)[0]!=c: self.exceptions[sig]=c

    def _generate(self,sig):
        miss=[]
        if self.mode=='T':
            c=infer(self.tree,sig,miss)
            return c,('nearest' if miss else 'table')
        name,ctrl=fields(sig,self.mode)
        if name not in self.ids: return (), 'unknown'
        c=infer(self.tree,ctrl,miss)
        if ROLE[0] not in c: return c,'literal'
        z=expand(self.words,(self.ids[name],-1,-1),c)
        if any(a>=NUM or a<0 for a in z):return (), 'missing'
        return z,('nearest-frame' if miss else 'bound')

    def predict(self,q):
        sig=signature(q)
        if sig in self.exceptions:return self.exceptions[sig],'residual'
        return self._generate(sig)

OPS=['amount', 'act', 'respond', 'cost', 'level', '@amount', '@act', '@respond', '@cost', '@level', 'max', 'min', 'sum', 'mean', 'count', 'some', '+', '*', '-', '/', 'ge', 'and', 'where', 'sign', 'precede', '+power', '>=threshold', '<=energy', '<=energy+1', '>=guard', 'loseArmor', 'cap', 'clamp0', 'ceil', '<=15', 'positive', 'not', 'feasible', 'limit', 'dup', 'swap', 'think', 'sumSubset', 'maxGroup', 'maxA', 'maxB', 'return', 'neural']
LEAVES=(0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 38)
UNARY=(10, 11, 12, 13, 14, 15, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 42, 43, 44, 45)
BINARY=(16, 17, 18, 19, 20, 21, 22, 23, 24)

class Split:
    """Extra diagnostic. Same factor.best_table on the goal x reduction table.
    Exact replay on single-context demonstrations is always tagged separately.
    """
    def __init__(self,rows):
        self.exceptions={}; self.trees={}; self.conflicts=0
        groups=defaultdict(lambda:defaultdict(Counter))
        for q,c in rows:
            g,r,o,d,f=signature(q)
            groups[(o,d,f)][g,r][canon(c)]+=1
        for scope,sub in groups.items():
            self.conflicts+=sum(len(hist)>1 for hist in sub.values())
            size=Counter(g for g,r in sub)
            regular={}
            for key,hist in sub.items():
                if size[key[0]]>=2:regular[key]=majority(hist)
                else:self.exceptions[scope,key]=majority(hist)
            if regular:self.trees[scope]=best_table(regular)[1]

    def predict(self,q):
        g,r,o,d,f=signature(q); scope=(o,d,f); key=(g,r)
        if (scope,key) in self.exceptions:return self.exceptions[scope,key],'single-context'
        if scope not in self.trees:return (), 'unknown'
        tree=self.trees[scope];miss=[]
        c=infer(tree,key,miss)
        return c,('nearest' if miss else 'table' if 'leaf' in tree else 'factor')

def fit(rows,mode):
    return Split(rows) if mode=='BS' else Binder(rows,mode)
