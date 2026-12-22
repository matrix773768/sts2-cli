"""Public-source development smoke test. Requires numpy and original source directory.
Synthetic facts are used only here. Never consume original evaluation splits or weights.
"""
import ast, hashlib, json, sys, random, itertools
from pathlib import Path
from fractions import Fraction
from itertools import combinations, permutations
from functools import lru_cache
from collections import Counter
import numpy as np
from binding import fit, OPS, signature
HERE=Path(__file__).resolve().parent

def load(root):
    hashes=json.loads((HERE/'sources.json').read_text())
    code={}
    for name,expected in hashes.items():
        p=root/'docs'/('grm-5' if name in ('world.py','machine.py','mentor.py') else 'grm-research-1')/name
        if not p.exists(): p=root/name
        s=p.read_text(encoding='utf-8-sig').rstrip()
        if hashlib.sha256(s.encode()).hexdigest()!=expected:raise ValueError(str(p))
        code[name]=s
    env=dict(np=np,Fraction=Fraction,itertools=itertools,combinations=combinations,permutations=permutations,
             lru_cache=lru_cache,random=random)
    for src,omit in [('machine.py',{'Batch','bank','keybytes'}),('world.py',{'challenge','canonical','primary'}),('mentor.py',{'pathcheck','material'})]:
        t=ast.parse(code[src])
        t.body=[x for x in t.body if isinstance(x,(ast.Assign,ast.ClassDef,ast.FunctionDef)) and getattr(x,'name',None) not in omit]
        exec(compile(t,src,'exec'),env)
    if OPS!=env['OPS']:raise ValueError('VM mismatch')
    return env

def score(env,rows,programs,k=64):
    m=len(rows)
    q=np.array([r[0] for r in rows],dtype=np.int32)
    n=np.array([len(r[1]) for r in rows])
    facts=np.zeros((m,5,8))
    for j,(_,w,_) in enumerate(rows):facts[j,:,:len(w)]=np.array([env['effects'](u) for u in w]).T
    vm=env['VM'](q,n,facts,k,True)
    valid=np.array([0<len(p)<=128 and p[-1]==env['END'] and all(0<=i<env['DIR'] for i in p) for p in programs])
    vm.error(np.flatnonzero(~valid),9)
    for t in range(min(128,max(map(len,programs)))):
        a=np.array([p[t] if valid[i] and t<len(p) else env['END'] for i,p in enumerate(programs)])
        vm.step(a,np.zeros(m),np.zeros(m))
    y=vm.finish()
    expected=np.array([env['number'](r[2]) for r in rows])
    return ((vm.fail==0)&(np.abs(y-expected)<1e-9)),vm.fail

def run(root):
    e=load(root)
    rnd=random.Random(160337091)
    def sample(l,j):return e['random_question'](rnd,l,j)
    panels=[[sample(l,j) for j in range(128)] for l in range(6)]
    train=[]; result=[]
    for l in range(6):
        for j in range(256):
            q=sample(l,j)[0]
            train.append((q,e['program'](q,reverse=bool(j%2))))
        for mode in ('T','B0','BF','BC','BS'):
            model=fit(train,mode)
            for i in sorted(set([l]+(list(range(l)) if l==5 else []))):
                rows=panels[i]
                answers=[model.predict(q) for q,_,_ in rows]
                ok,fail=score(e,rows,[a[0] for a in answers])
                reference=[e['program'](q) for q,_,_ in rows]
                if not score(e,rows,reference)[0].all(): raise ValueError('teacher failed')
                result.append(dict(mode=mode,after=l,test=i,n=len(rows),correct=int(ok.sum()),invalid=int((fail!=0).sum()),
                   sources=dict(Counter(z for c,z in answers)),conflicts=model.conflicts,exceptions=len(model.exceptions)))
    return result
if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1])),ensure_ascii=True,indent=2))
