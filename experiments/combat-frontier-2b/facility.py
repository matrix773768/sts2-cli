"""Attach only to the original DEV roles, with independent receipt paths."""
from resume import *
import native_env as ref
import types,inspect,random
sys.path.insert(0,str(P))
import native_build as nb, native_trial as tr, recheck as eq, native_stage as st
from native_env import port,live,be
from recheck import point,strip
def bind(fn,**overrides):
    return types.FunctionType(fn.__code__,dict(fn.__globals__,**overrides),fn.__name__,fn.__defaults__,fn.__closure__)
def guard(start=False):
    safe(start)
    state=be.watch()
    assert state['ac']==1 and state['ram']>=4e9,state
    return state
def put(k,obj):
    guard()
    p=OUT/k
    assert OUT in p.resolve().parents and not p.exists(),p
    be.write(p,obj)
    return digest(p)
def data(k):return be.read(OUT/k)
def prior(k):return be.read(SRC/k)
def old(m,r):
    return prior('dev/'+m+'-'+r['id']+'.gz')['result']
def binary(tag):
    if tag=='confirm1':return live_bin(tag)
    if tag in ('reval','g2','g3','g4','plain'):return nb.binary(tag)
    return bind(ref.build.binary,BASE=OUT/'build')(tag)
live_bin=live.binary
def check():
    cfg=bind(ref.verify,guard=guard)()
    roles=prior('intake.json')['groups']
    for k in ('dev','test'):assert roles[k]==ref.roster(k)
    assert len(roles['test'])==105 and len(roles['dev'])==47
    for k in ('i','prefix','donor'):assert not {r[k]for r in roles['dev']}&{r[k]for r in roles['test']}
    return cfg
def start():
    settings=check()
    bind(ref.setup,OUT=OUT,guard=guard)()
    live.binary=binary
    return settings
def dev():return ref.select(47)
def info():
    print(check(),guard())
    ns=collections.Counter();grp=collections.Counter()
    for j,r in enumerate(dev()):
        t=old('anchor/T',r);log=t['log']
        if j==0:
            print(r['cell'],list(t),t['mechanism'].keys())
            for z in log[:2]:
                u=z[-1]
                print(z[:4],u.get('options'),u.get('best'),u.get('agreed'))
        for o,turn,steps,amount,entry in log:
            opts=entry.get('options')
            if not opts:ns[entry.get('skip','unknown')]+=1;continue
            ns['entries']+=1
            ns['clip']+=bool(entry['clipped'])
            ns['opts']+=len(opts);ns['changed']+=entry['best']!=0
            ns['extra']+=sum(x[2]<-1 for x in opts)
            grp[min(turn,10)]+=1
    print(ns,grp,binary('reval'))
if __name__=='__main__':info()
