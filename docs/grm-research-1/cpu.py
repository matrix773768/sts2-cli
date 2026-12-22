"""Integer stack, exact subset expansion charges. Does not import the answer generator."""
from api import *
from functools import lru_cache
import operator as op
from typing import NamedTuple
BIN={'+':op.add,'-':op.sub,'*':op.mul,'le':op.le,'ge':op.ge}
REDUCE={'MAX':max,'MIN':min,'SUM':sum}
@lru_cache(7)
def packs(n):
    assert 1<=n<=MAX_N
    return tuple(tuple(j for j in range(n) if m>>j&1) for m in range(1,1<<n))
class Meter(NamedTuple):
    answer:int
    status:int
    steps:int
    reads:int
    cells:int
    work:int
    visited:int
    looked:int
class Fail(Exception):pass
def run(code,w,trail=None,block=None):
    s,e,t,signal,rows=w
    n=len(rows)
    stack=[]
    reads=cells=work=visited=looked=steps=0
    num=lambda x:isinstance(x,int)
    def check(x):
        if x is not None and not -2**30<x<2**30:raise Fail(7)
        return x
    def account(k):
        nonlocal work
        work+=int(k)
        if work>MAX_WORK:raise Fail(5)
    def finish(status=0,value=ERROR):
        return Meter(value,status,steps,reads,cells,work,visited,looked)
    try:
        if not 1<=n<=MAX_N:raise Fail(1)
        for i in code:
            steps+=1
            if steps>WIDTH:raise Fail(2)
            if not 0<=i<NUM:raise Fail(3)
            a=OP[i]
            account(1)
            if a=='STOP':
                if len(stack)!=1 or isinstance(stack[0],tuple):raise Fail(4)
                return finish(0,EMPTY if stack[0] is None else int(stack[0]))
            if a=='LOOK' or a in FIELDS:
                reads+=1
                cells+=1 if a=='LOOK' else n
                account(1 if a=='LOOK' else n)
                if reads>LIMIT or a==block or block=='all':raise Fail(5)
                if a=='LOOK':
                    if steps!=1:raise Fail(6)
                    looked=1
                else:
                    k=FIELDS.index(a)
                    visited|=1<<k
                    stack.append(tuple(x[k] for x in rows))
            elif a in ('strength','energy','target'):
                stack.append({'strength':s,'energy':e,'target':t}[a])
            elif a=='COPY':stack.append(stack[-1])
            elif a=='TURN':stack[-2],stack[-1]=stack[-1],stack[-2]
            elif a in BIN:
                y=stack.pop();x=stack.pop();fn=BIN[a]
                if x is None or y is None:
                    if isinstance(x,tuple) or isinstance(y,tuple):raise Fail(4)
                    z=None
                elif num(x) and num(y):z=check(int(fn(x,y)))
                else:
                    m=len(y) if num(x) else len(x)
                    if num(x):x=(x,)*m
                    if num(y):y=(y,)*m
                    if len(y)!=m:raise Fail(4)
                    account(m)
                    z=tuple(check(int(fn(u,v))) for u,v in zip(x,y))
                stack.append(z)
            elif a=='Z':
                x=stack.pop();account(len(x))
                stack.append(tuple(max(0,k) for k in x))
            elif a=='SET':
                x=stack.pop()
                if len(x)!=n:raise Fail(4)
                account(n*(1<<(n-1)))
                stack.append(tuple(check(sum(x[j] for j in u)) for u in packs(n)))
            elif a=='KEEP':
                y=stack.pop();x=stack.pop()
                if len(x)!=len(y) or any(j not in (0,1) for j in y):raise Fail(4)
                account(len(x))
                stack.append(tuple(k for k,m in zip(x,y) if m))
            elif a in REDUCE:
                x=stack.pop()
                account(len(x))
                stack.append(check(REDUCE[a](x)) if x else None)
            else:raise Fail(3)
            if len(stack)>12:raise Fail(8)
            if trail is not None:trail.append((a,signal if a=='LOOK' else list(stack),reads,work))
        return finish(2)
    except Fail as f:return finish(f.args[0])
    except (TypeError,IndexError):return finish(4)
