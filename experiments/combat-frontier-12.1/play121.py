"""Live public-only callbacks. No pairing, witness, history or teacher at decision time."""
from mount121 import rt
from lab121 import *
from pass121 import Propagate
from run121 import loadmodel,net,torch,np,tensor_digest,BASE
from net121 import PUBLIC
ARMS=['Plan','F','C','N','M','H']
def install(arms):
    result={}
    rt.a.engines.clear()
    base=rt.ev.load()
    for a in arms:
        if a=='Plan':continue
        if a=='F':result[a]=net.Quotes(base)
        elif a=='H':result[a]=Propagate(base)
        else:result[a]=net.Quotes(loadmodel(a))
    return result
def deploy(eng,arm):
    rt.a.engines.clear()
    if arm=='Plan':return 'Adapter'
    if arm=='H':rt.a.engines['E12']=eng[arm];return 'E12'
    rt.a.engines['KB']=eng[arm]
    return 'B12'
def live(host,eng,arm,b,off=None):
    mode=deploy(eng,arm)
    tick=time.perf_counter()
    y=rt.play(host,b,mode,off)
    elapsed=time.perf_counter()-tick
    w=y['world'];end=w['settled'][0]
    return dict(seconds=elapsed,wall=y['wall'],stats=y['f11'],models=y['models11'],hp=end['hp'],win=end['win'],
        tape=w['tape'],records=list(rt.a.details),trace=w['search_log'],evidence=y.get('updates',[]))
def first(y,t=None):
    z=y['trace'][0];leaf=z['f6'];choice=leaf['result7']
    if t:
        assert z['step']==t['step'] and leaf['offer']['words']==t['words']
        assert y['tape'][:t['step']+len(leaf['commit'])]==t['prefix']+leaf['commit']
    assert leaf['commit']==leaf['offer']['words'][leaf['pick']]and choice['pick']==leaf['pick']
    return choice
def hard():
    return [(r,b)for r,b in read(F/'panels/pilot.gz')if r['cell'] in CELLS]
def pilot():
    guard()
    menu=read(F/'panels/pilot.gz')
    jobs=[menu[i]for i in [9,11,1]]
    eng=install(['Plan','M','F','H'])
    with closing(rt.connect())as host:
        for r,b in jobs:
            rows={}
            for a in eng:
                t=eng[a];store=[]
                def after(m,x,ans):
                    active=ans['query'][:,:,2]
                    store.append([rt.a.details[-1]['step'],len(x[0]),active.sum(0).tolist(),tensor_digest(x)])
                if a=='M':h=t.m.register_forward_hook(after)
                y=live(host,eng,a,b)
                if a=='M':h.remove()
                rows[a]=dict(y=y,store=store)
                print(r['id'],a,round(y['seconds'],3),y['hp'],len(y['trace']),len(store),[x[:2]+[x[2][6]]for x in store[:4]],flush=True)
            save(W/f"wire/pilot/{r['id']}.gz",rows)
        assert not host.identity()['denied']
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
