"""Preselected public-segment diagnostics. T proposals never enter an F decision."""
from follow3 import *
import traceback
def prepare():
    a=[]
    for j in [0,6,33,42,3,39]:
        r=roster('dev')[j];t=fac.old('anchor/T',r)
        f=get(W/f'screen/k-{j}.gz');assert f['cfg']==F
        e=t['log'][0][-1];paths=[x[0]for x in e['options']]
        y=f['result'];i=next(i for i,w in enumerate(paths)if w==y['tape'][:len(w)])
        k=e['best'];assert paths[k]==t['tape'][:len(paths[k])]
        order=list(dict.fromkeys([k,i]))
        for other in sorted(range(len(paths)),key=lambda n:(paths[n][0]in [paths[k][0],paths[i][0]],n)):
            if other not in order and len(order)<3:order.append(other)
        a.append(dict(j=j,r=r,t=k,f=i,keys=order,paths=[paths[u]for u in order],offered=paths))
    plan=dict(groups=a,draws=16,tag='reval',exe=fac.binary('reval'),cfg=F,
             hypothesis='F vs T on matching offered prefixes. First 8 streams for exploratory best-of-three, last 8 for fixed confirmation. Compare frozen first choices on all 16.',stream='frontier3/recheck')
    lock('OFFLINE-LOCK',plan,[HOST/'build/bridge/pin.json'])
    print([(q['j'],q['keys'])for q in a])
def world(j,k):
    return int(hashlib.sha256(f'frontier3/recheck/{j}/{k}'.encode()).hexdigest()[:15],16)
def collect(lane,n,stop):
    t0=time.monotonic()
    attach();live.binary=fac.binary;port.instrument()
    p=get(D/'OFFLINE-LOCK.json')['plan']
    assert p['exe']==fac.binary('reval')and p['cfg']==F
    with fac.closing(Planner('bridge',W/f'recheck/{lane}-{n}-{stop}.log'))as b,fac.closing(port.Host('reval',math=False))as h,fac.closing(port.Paired())as probe:
        h.paired=probe
        for k in range(min(stop,p['draws'])):
            for l,g in enumerate(p['groups']):
                if (len(p['groups'])*k+l)%n!=lane:continue
                j=g['j'];r=g['r'];ticket=world(j,k)
                for i,w in enumerate(g['paths']):
                    for m in ('TF' if (i+j+k)%2 else 'FT'):
                        path=W/f'recheck/{j}-{k}-{i}-{m}.gz'
                        if path.exists():continue
                        guard()
                        try:
                            if m=='T':
                                opt=dict(at=0,ticket=ticket)
                                if i:opt.update(rule=dict(mode='reprice',at=0,anchor=g['paths'][0],word=w))
                                root=port.base(r,h.probe)
                                c=port.clock()
                                y=port.run(h,root,r,opt,False)['result'];y.update(cpu=port.clock()-c)
                                assert [z[0]for z in y['log'][0][-1]['options']]==g['offered']
                            else:
                                y=measure(b,dict(**port.req(r),options=F,force=w,at=0,ticket=ticket,save=True))
                            assert y['tape'][:len(w)]==w
                            obs=port.frames(r,ticket,y['tape'],probe,0)
                            assert obs[-1]['settled']==y['settled']
                            if m=='F':
                                assert all(u['state'][0]==v['board']for u,v in zip(y['log'],obs))
                                y.update(port.evidence(obs,y['tape']))
                            else:
                                assert all(y[a]==v for a,v in port.evidence(obs,y['tape']).items())
                            rootsha=port.sha(orjson.dumps(obs[:len(w)+1]))
                            obj=dict(tag=m,world=ticket,word=w,result=y,verified=rootsha)
                        except Exception as err:
                            obj=dict(tag=m,world=ticket,word=w,error=str(err),stack=traceback.format_exc())
                            if stop<16:print(obj['stack'][-800:]);raise
                        record(path,obj)
                print(j,k,round(time.monotonic()-t0),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='lock':prepare()
    else:collect(*map(int,sys.argv[1:]))
