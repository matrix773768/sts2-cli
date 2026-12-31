"""Prospective second-stage native pilot. No future labels in run configuration."""
from native_trial import *
def policy(style,version):
    cfg=rule(style,second=True,z=0.2,lead=False,trace=True)
    if version=='second':return cfg
    if version=='long':
        return dict(cfg,limit=6,stop=10,survey=12,layers=7,width=4,pilot=16,confirm=47,scale=95,lead=True,margin=.55,z=.45)
    if version=='stable':
        return dict(cfg,limit=5,stop=9,survey=12,layers=6,width=5,pilot=20,confirm=64,scale=80,lead=True,margin=.50,z=.38)
    raise KeyError(version)
def desc(v):
    extras=[z[-1]['resource']for z in v['log']if 'resource'in z[-1]]
    multi=[x['focus']for x in extras if x.get('focus')]
    switch=[x for x in extras if x.get('status')=='changed']
    return dict(inspect=len(extras),update=len(switch),lead=sum(x.get('new',False)for x in extras),
                split=len(multi),trades=sum(x[0]for x in multi),tables=sum(x[1]for x in multi),margins=sum(x[3]for x in multi),
                steps=sum(x['steps']for x in extras),drops=sum(x['status'].endswith('_gap')for x in extras))
def pilot(tag,label,arms,n,lane=0,lanes=1):
    verify();setup()
    live.binary=binary
    head=binary(tag)
    with closing(port.Host(tag))as host:
        for j,r in enumerate(select(n)):
            if j%lanes!=lane:continue
            root=port.base(r,host.probe)
            t=get('dev/anchor/T-'+r['id']+'.gz')['result']
            order=arms if j%2==0 else list(reversed(arms))
            for mode in order:
                key='dev/'+label+'/'+mode+'-'+r['id']+'.gz'
                opt={} if mode=='off'else dict(rule=policy(mode,label))
                if (OUT/key).is_file():
                    o=get(key);assert o['cfg']==opt and o['binary']==head
                    continue
                guard()
                x=port.run(host,root,r,opt,False)['result']
                assert x['backend']=='native'
                if mode=='off':
                    for k in ('log','tape','drink','settled','fees','won'):assert x[k]==t[k]
                elif label=='second'and mode in ('fixed','pooled'):
                    ref=get('dev/scout1/'+('fixed' if mode=='fixed'else 'front')+'-'+r['id']+'.gz')['result']
                    assert ref['tape']==x['tape'],j
                detail=desc(x)
                if detail['update']==0:assert t['tape']==x['tape']
                save_native(key,dict(r=r,result=x,cfg=opt,binary=head,when=now()))
                print(j,mode,x['settled']-t['settled'],round(x['whole']/1e6),detail['split'],detail['margins'],detail['lead'],detail['update'],flush=True)
if __name__=='__main__':
    pilot(sys.argv[1],sys.argv[2],sys.argv[3].split(','),*map(int,sys.argv[4:]))
