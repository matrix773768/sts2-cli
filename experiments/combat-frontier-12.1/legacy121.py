"""Re-enumerate F12 short payment and separate intent approximation."""
from lab121 import *
from law12 import states,pressure,valid
def old_cost():
    native=read(F/'review/physical.gz')
    approx=read(F/'review/rectangles.gz')
    old={(x['root'],x['result']):x for x in native}
    first={(x['root'],x['type']):x for x in approx}
    allrows=[];counts=Counter()
    for p in sorted((F/'pairs/dev').glob('*.gz')):
        v=read(p);r=v['r'];seen=set()
        for w in range(1,9):
            pair=v['z'][2*w:2*w+2]
            if not all(x['arrived']and x['nodes']for x in pair):continue
            b=[x['nodes'][0]['b']for x in pair]
            if not all(y['enemies']and valid(y['enemies'][0])and y['enemies'][0]['kind']==r['target']for y in b):continue
            hp=[y['enemies'][0]['hp']for y in b]
            curves=[]
            for z in pair:
                vals=[]
                for i,u,a,c,n,_ in states(z['nodes']):
                    if not u or not u['enemies']or u['enemies'][0]['kind']!=r['target']:continue
                    foe=u['enemies'][0];h=foe['hp']
                    if h<1000000:vals.append([h,u['block'],n,a,i,len(c)])
                curves.append(vals)
            for threshold in (None,0,5):
                for inc in (0,3,6,9,12,-3,-6):
                    cap=max(1,min(hp)-inc)
                    d=[[max(0,u-cap),pressure(y)if threshold is None else threshold]for u,y in zip(hp,b)]
                    if d[0]==d[1]:continue
                    C=[]
                    for pool,u in zip(curves,hp):
                        for demand,block in d:
                            if threshold is None:
                                val=min(([n+max(0,block-g),a,max(0,u-h),g,n]for h,g,n,a,i,k in pool if max(0,u-h)>=demand),default=None)
                            else:
                                val=min(([n,a,i,h,g]for h,g,n,a,i,k in pool if 0<h<=u-demand and g>=block and k<=2),default=None)
                            C.append(val)
                    ok=[v is not None for v in C]
                    match=all(ok);flip=ok[0]!=ok[2]or ok[1]!=ok[3]
                    if not(match or flip):continue
                    label=('complete'if threshold is None else 'rectangle')if match else 'flip'
                    k=(threshold is None,label)
                    if k not in seen:
                        seen.add(k)
                        if threshold is None:
                            ref=first[r['root'],label]
                            assert (ref['needs'],ref['C'],ref['w'])==(d,C,w)
                        else:
                            ref=old[r['root'],label]
                            assert (ref['d'],ref['proof'],ref['world'])==(d,C,w)
                        counts[str(k)]+=1
                    allrows.append([r['root'],threshold,w,inc,d,C,label])
    assert counts['(False, \'rectangle\')']==28 and counts['(False, \'flip\')']==18
    print(counts,Counter(x['d'][0][1]for x in native),flush=True)
    save(W/'frozen/prefix.gz',dict(rows=allrows,counts=counts))
def history():
    assert digest(F/'ledger.gz')==read(F/'closed.json')['sha256']
    h=read(F/'stat/hard.gz')['by']['E12']
    sizes=Counter()
    for r in h.values():sizes.update(r['sizes'])
    assert not sizes['strict']
    info=read(F/'review/training.json')
    rec={r['run']:r for r in info if r['run']in (KB,'noP4_120_full')}
    for tag in rec:
        run=read(F/f'models/{tag}/run.json')
        assert run['sha']==digest(F/f'models/{tag}/value.pt')
        rec[tag]['counts']=run['counts']
    import torch
    # Recreate the old test with two graph constructions, including a missing gradient.
    x=torch.tensor(1.2,requires_grad=True)
    k=x.square();p=x*1.7
    checks=[]
    for branch in (p,p.detach()):
        loss=k+.45*branch
        checks.append([((k+branch*0)-k).item(),torch.autograd.grad(loss,x,retain_graph=True)[0].item()])
    assert checks[0][0]==checks[1][0]==0 and checks[0][1]!=checks[1][1]
    print('hard',len(h),sizes['strict'],checks,flush=True)
    save(W/'frozen/legacy.gz',dict(hard=len(h),sizes=sizes,graph=checks,parents=rec))
if __name__=='__main__':history();old_cost()
