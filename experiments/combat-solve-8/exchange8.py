
"""Reprice a new complete player on the very same public stops already priced
for j. This is deliberately a matched diagnostic, not on-policy exposure."""
from policy8 import evaluate
from policyread8 import *
def build(tag,arm,label):
    preflight()
    pool=read(Z/'stops/stops21.gz')['stops']
    q=read(Z/'proof/valid23.gz')['results']
    at=NS()
    with worker8(tag)as u:
        out=[];n=0;seen=Counter()
        for r in q:
            if r['status']!='complete':continue
            i=r['i'];v=pool[i];g,s=subject(v)
            q0,_=quote(g,s,u,arm,0)
            w=dict(v,path=q0['path'])
            lim=24000 if i==283 else 3600
            x=evaluate(u,w,arm,lim,26 if i==283 else 6)
            x.update(tag=tag,arm=arm,i=i,path=w['path'],rank=v['rank'],key=v['id'])
            seen[x['status']]+=1
            out.append(x);n+=1
            if len(out)>=48:
                save(f'policytrial/{label}/{out[0]["i"]}.gz',out);out=[]
                print(n,seen,round((NS()-at)/1e9,2),timestamp(),flush=True)
        if out:save(f'policytrial/{label}/{out[0]["i"]}.gz',out)
        print(n,seen,round((NS()-at)/1e9,2),timestamp())
def compare(tag,arm,label):
    preflight()
    pool=read(Z/'stops/stops21.gz')['stops']
    with (D/'STOP-PRICE.csv').open(encoding='utf8')as f:data=list(csv.DictReader(f))
    rival=read(Z/'proof/checked-rival25.gz')['rows']
    others={x['i']:x for x in read(Z/'proof/band-ladder26-4.gz')['rows']}
    expected={int(x['i'])for x in data if x['price']}
    tally=Counter();out=[];start=NS()
    with worker8(tag)as u:
        for p in sorted((Z/'policytrial'/label).glob('*.gz')):
            for x in read(p):
                i=x['i'];v=pool[i];r=data[i];expected.remove(i)
                assert i==int(r['i'])and x['tag']==tag and x['arm']==arm and x['rank']==v['rank']==r['rank']and x['key']==v['id']
                t=dict(i=i,rank=x['rank'],arm=arm,q=int(r['quote']),room=r['room'],old=r['old'],j=r['price'],j_cert=r['cert'],
                       changed=v['path']!=x['path'],status=x['status'],ev='',lower=r['lower'],diff='',worst='',gapmax='',gapmin='')
                if x['status']=='complete':
                    price=review(u,x,dict(v,path=x['path']))
                    feasible=F(r['price']);low=F(r['lower'])
                    if i in others:
                        z=others[i];last=z['trials'][-1]
                        low=max(low,F(last['best_lo'],10**9))
                        if last['origin']is not None:feasible=min(feasible,F(z['trials'][last['origin']]['result']['ev']))
                    for y in rival:
                        if y['i']==i:feasible=min(feasible,F(y['ev']))
                    assert low<=min(price,feasible)
                    hi=price-low;lo=max(F(),price-feasible)
                    t.update(ev=str(price),lower=str(low),diff=str(F(r['price'])-price),worst=x['worst'],gapmax=str(hi),gapmin=str(lo),
                        status='equal'if hi==0 else'within'if hi<=2 else'over'if lo>2 else'undecided')
                else:assert 'pi'not in x
                tally[t['status']]+=1;out.append(t)
            if len(out)%96==0:print(tally,round((NS()-start)/1e9,2),timestamp(),flush=True)
    assert not expected
    out.sort(key=lambda t:t['i'])
    save(f'proof/exchange-{label}.gz',out)
    csv8(D/f'COMPARE-{arm}.csv',out)
    print(tally,Counter(t['status']for t in out if not t['q']),round((NS()-start)/1e9,2),timestamp())
if __name__=='__main__':
    if sys.argv[1]=='build':build(*sys.argv[2:])
    elif sys.argv[1]=='check':compare(*sys.argv[2:])
    else:raise ValueError
