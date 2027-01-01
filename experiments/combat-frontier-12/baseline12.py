"""F11 reference replay. Preload only the designated eight regression cases."""
from lab12 import *
import adapt11 as a, unit11 as u
import torch
torch.set_num_threads(1)

def compare(oldx,newx):
    left=oldx['result']['world'];right=newx['world']
    for k in ('audit_root_public','tape','settled','ov_end','status'):
        assert left[k]==right[k],k
    assert len(left['search_log'])==len(right['search_log'])
    n=0;delta=0;depth=Counter()
    for x,y in zip(left['search_log'],right['search_log']):
        for k in ('step','chosen','prefixes'):assert x.get(k)==y.get(k),k
        p=x.get('f6') or {};q=y.get('f6') or {}
        for k in ('pick','commit'):assert p.get(k)==q.get(k),k
        if 'result7' not in p:continue
        assert p['offer']['words']==q['offer']['words']
        for v,w in zip(p['result7']['steps'],q['result7']['steps'],strict=True):
            assert v['job']==w['job']
            for v1,v2 in zip(v['values'],w['values'],strict=True):
                if v1 is None:assert v2 is None;continue
                n+=1;delta=max(delta,abs(v1-v2))
            depth[v['job']['depth']]+=v['cCount']
    assert delta<=.0002
    return dict(quotes=n,error=delta,depth=depth,steps=len(right['tape']),hp=right['settled'][0]['hp'],
                tape=sig(right['tape']),entry=sig(right['audit_root_public']),seconds=newx['wall'])
def run():
    guard()
    panel=read(old.H/'panel-hard.gz')
    refs=[]
    for cell in CELLS:
        for r,b in [(r,b) for r,b in panel if r['cell']==cell][:2]:
            for method in ['Plan','KB']:
                path=next(old.W.glob('forward[01]/'+method+'/'+r['id']+'.gz'))
                refs.append((r,b,method,read(path)))
    a.engines['KB']=u.restore()
    cs=u.cases()
    net=a.engines['KB']
    def quote(xs):
        net.reset()
        return net.prices(xs,None,1)
    y=quote(cs);t=time.perf_counter()
    err=max(abs(p-q) for p,q in zip(y,quote(cs[::-1])[::-1]))
    err=max(err,max(abs(p-quote([c])[0])for c,p in zip(cs,y)))
    assert err<.0002
    print('cold',len(cs),err,time.perf_counter()-t,flush=True)
    evidence=[]
    with closing(a.connect()) as host:
        for r,b,m,z in refs:
            guard(False)
            for version in (['Plan','Adapter'] if m=='Plan' else ['KB']):
                x=a.run(host,b,version)
                v=compare(z,x)
                print(r['id'],version,v['seconds'],v['error'],v['depth'],flush=True)
                evidence.append(dict(id=r['id'],cell=r['cell'],arm=version,**v))
        assert not host.identity()['denied']
    save(W/'reference.json',dict(rows=evidence,max_error=err,cold=len(cs)))
if __name__=='__main__':run()

