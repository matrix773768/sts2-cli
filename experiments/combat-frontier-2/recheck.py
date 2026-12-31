"""Fresh conditional paired futures from all first changes. One action boundary, then T."""
from native_trial import *
import random
def point(y,at):return next(p[-1]for p in y['log']if p[0]==at)
def strip(u):return {k:v for k,v in u.items()if k!='resource'}
def cases(sub,items,source):
    u=[]
    for num,r in enumerate(items):
        y=get(source(sub,'T',r))['result']
        records={}
        for m in sub:
            z=get(source(sub,m,r))['result']
            hits=[p for p in z['log']if p[-1].get('resource',{}).get('status')=='changed']
            if not hits:
                assert z['tape']==y['tape']
                continue
            off=hits[0][0]
            q=hits[0][-1]
            assert point(y,off)==strip(q) and z['tape'][:off]==y['tape'][:off]
            opt=q['resource']
            top=q['options'][q['best']][0];other=opt['committed']
            assert top!=other and y['tape'][off:off+len(top)]==top and z['tape'][off:off+len(other)]==other
            key=r['id']+'-'+str(off)
            if key not in records:
                records[key]=dict(name=key,j=num,r=r,at=off,prior=strip(q),prefix=z['tape'][:off],paths=[top],methods={},meta={})
            g=records[key]
            if other not in g['paths']:g['paths'].append(other)
            g['methods'][m]=g['paths'].index(other)
            g['meta'][m]=opt
        u.extend(records.values())
    return u
def ticket(label,g,k):
    return 2**60+int(hashlib.sha256(orjson.dumps(['F2-FRESH',label,g['name'],k])).hexdigest()[:15],16)
def register(label,tag,n,modes):
    if label.startswith('dev'):
        u=cases(modes,select(47),lambda _,m,r:'dev/'+('anchor/T'if m=='T'else m)+'-'+r['id']+'.gz')
    else:
        u=cases(modes,roster('test'),lambda _,m,r:'score/'+m+'-'+r['id']+'.gz')
    ids=[ticket(label,g,k)for g in u for k in range(n)]
    assert len(ids)==len(set(ids))
    record=dict(when=now(),label=label,exe=binary(tag),tag=tag,n=n,cases=u,
            tickets=hashlib.sha256(orjson.dumps(ids)).hexdigest(),modes=modes)
    sha=save_native('recheck/'+label+'.gz',record)
    print(label,len(u),sum(len(g['paths'])for g in u),n,sha)
def run(label,lane,total):
    verify();setup()
    pre=get('recheck/'+label+'.gz')
    tag=pre['tag'];assert binary(tag)==pre['exe']
    live.binary=binary
    jobs=[(j,k)for k in range(pre['n'])for j in range(len(pre['cases']))]
    start=time.perf_counter()
    with closing(port.Host(tag))as host,closing(port.Paired())as probe:
        host.paired=probe
        done=0
        for num,(j,k)in enumerate(jobs):
            if num%total!=lane:continue
            g=pre['cases'][j]
            key=f"recheck/{label}/{g['name']}-{k}.gz"
            if (OUT/key).exists():continue
            r=g['r'];at=g['at'];env=ticket(label,g,k)
            root=port.base(r,host.probe)
            order=list(range(len(g['paths'])));random.Random(env).shuffle(order)
            u=[None]*len(order)
            for idx in order:
                opt=dict(at=at,ticket=env)
                word=g['paths'][idx]
                if idx:opt.update(rule=dict(mode='reprice',at=at,anchor=g['paths'][0],word=word))
                v=port.run(host,root,r,opt,False)['result']
                assert strip(point(v,at))==g['prior']
                assert v['tape'][:at+len(word)]==g['prefix']+word
                if idx:assert point(v,at)['resource']==dict(status='bound',committed=word)
                u[idx]=v
            assert len({x['public']for x in u})==1
            save_native(key,dict(j=j,col=k,ticket=env,order=order,runs=u))
            done+=1
            if done%10==1:print(label,lane,done,j,k,round(time.perf_counter()-start,1),[x['settled']for x in u],flush=True)
    print(label,lane,'done',done,flush=True)
if __name__=='__main__':
    if sys.argv[1]=='register':register(sys.argv[2],sys.argv[3],int(sys.argv[4]),sys.argv[5:])
    else:run(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
