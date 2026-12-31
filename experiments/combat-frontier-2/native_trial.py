"""One host per process, four independent native proofs via the frozen host."""
from native_build import *
def rule(style,**kw):
    return dict(dict(mode=style,limit=4,stop=8,minhp=18,width=4,survey=8,layers=6,pilot=9,confirm=24,margin=0.8,scale=85,trace=True),**kw)
def diag(t):
    z=[v[-1]['resource']for v in t.get('log',[])if 'resource'in v[-1]]
    return (len(z),sum(1 for d in z if d['status']=='changed'),sum(d.get('adjust',[0])[0]for d in z))
def sample(tag,label,n,arms,exact=True):
    verify();setup()
    live.binary=binary
    v=be.ten.get('freeze.json')['cfg']
    print('start',tag,guard(),flush=True)
    with closing(port.Host(tag))as host:
        for r in select(n):
            liveentry=port.base(r,host.probe)
            for mode in arms:
                key='dev/'+label+'/'+mode+'-'+r['id']+'.gz'
                if (OUT/key).exists():continue
                guard()
                opt={} if mode=='off' else dict(rule=rule(mode))
                run=port.run(host,liveentry,r,opt,False)
                x=run['result']
                if mode=='off' and exact:
                    anchor=get('dev/anchor/T-'+r['id']+'.gz')['result']
                    for k in ('backend','log','tape','won','settled','fees','drink'):
                        assert x[k]==anchor[k],(r['id'],k)
                print(r['id'],mode,x['settled'],round(x['whole']/1e6),diag(x),flush=True)
                save_native(key,dict(r=r,result=x,cfg=opt,binary=binary(tag),when=now()))
if __name__=='__main__':sample(sys.argv[1],sys.argv[2],int(sys.argv[3]),sys.argv[4].split(','))
