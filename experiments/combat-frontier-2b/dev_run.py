"""Real native paired pilot on original 47 DEV episodes only."""
from facility import *
def rule5(mode,version):
    c=tr.rule(mode,recourse=True,limit=6,stop=10,survey=12,layers=7,width=5,pilot=14,confirm=44,
            margin=.56,z=.43,pilot_z=.55,duration=2,nesting=2,candidates=4,gate=1.1)
    if version in ('r5','r5b'):return c
    if version=='r5all':return dict(c,limit=1,width=12,pilot=32,confirm=48,shadow=True)
    raise ValueError(version)
def instructions(version,arm):
    if arm=='off':return {}
    if version.startswith('r5'):return dict(rule=rule5(arm,version))
    raise ValueError(version)
def validate(y,t):
    assert y['backend']==t['backend']=='native'
    notes=[(q[0],q[-1])for q in y['log']if q[-1].get('resource',{}).get('status')=='changed']
    for step,meta in notes:
        word=meta['resource']['committed']
        assert y['tape'][step:step+len(word)]==word
    if not notes:
        assert y['tape']==t['tape']and y['fees']==t['fees']and y['settled']==t['settled']
    else:
        u,h=notes[0]
        assert point(t,u)==strip(h) and y['tape'][:u]==t['tape'][:u]
    return notes
def run(tag,version,n,arms,lane=0,total=1):
    start()
    cfg=binary(tag)
    with closing(port.Host(tag,math=False))as host:
        for j,r in enumerate(dev()[:n]):
            if j%total!=lane:continue
            t=old('anchor/T',r)
            root=port.base(r,host.probe)
            s=j%len(arms)
            for arm in arms[s:]+arms[:s]:
                key=f'{version}/{arm}-{j}.gz'
                q=instructions(version,arm)
                if (OUT/key).exists():
                    obj=data(key);assert obj['cfg']==q and obj['bin']==cfg and obj['r']==r
                    continue
                if now()>=HAND:return
                guard()
                y=port.run(host,root,r,q,False)['result']
                v=validate(y,t)
                if arm=='off':assert all(y[x]==t[x]for x in ['log','tape','fees','settled','won','drink'])
                put(key,dict(cfg=q,bin=cfg,r=r,result=y,when=now()))
                sites=[s[-1]['resource']for s in y['log']if 'resource'in s[-1]]
                print(version,j,arm,len(sites),len(v),y['settled']-t['settled'],round(y['whole']/1.e9,2),flush=True)
if __name__=='__main__':run(sys.argv[1],sys.argv[2],int(sys.argv[3]),sys.argv[4].split(','),*map(int,sys.argv[5:]))
