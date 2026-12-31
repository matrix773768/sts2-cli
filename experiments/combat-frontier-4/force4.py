"""Offline intervention only, outside every decision binary."""
from edition4 import *
from bench4 import Client,measure,request
import traceback
def execute(h,r,j,ticket,word,at,b,arm):
    assert at<len(word)
    if arm=='T':
        root=port.base(r,h.probe)
        fn=h.lab.run
        def override(job,*args,**kw):
            assert job['resalt_at']==at and 'audit_force'not in job
            return fn(dict(job,audit_force=word),*args,**kw)
        h.lab.run=override
        try:
            c=port.clock()
            y=port.run(h,root,r,dict(at=at,ticket=ticket),False)['result']
            y['cpu']=port.clock()-c
        finally:h.lab.run=fn
        assert y['backend']=='native'
        assert not y['log']or y['log'][0][0]>=len(word)
    else:
        y=measure(b,dict(**request(r,F),visit=True,force=word,at=at,ticket=ticket))
    assert y['tape'][:len(word)]==word
    obs=port.frames(r,ticket,y['tape'],h.paired,at)
    assert obs[-1]['settled']==y['settled']
    e=port.evidence(obs,y['tape'])
    if arm=='T':
        assert all(y[k]==v for k,v in e.items())
    else:
        assert all(a['state'][0]==o['board']for a,o in zip(y['log'],obs))
        y.update(e)
    return dict(result=y,segment=obs[:len(word)+1],word=word,condition=ticket)
def world(j,z,k):
    return int(hashlib.sha256(f'FRONTIER4/independent/atlas/{j}/{z}/{k}'.encode()).hexdigest()[:15],16)
def runset(lane,n,smoke=False):
    attach();guard(True)
    if smoke:
        plan=[dict(key='check',j=33,z=0,arms=[[2,0,0],[0,0,0,0]],count=1)]
    else:
        reg=get(D/'CHECKS.json')
        assert all(digest(R.parent/k)==v for k,v in reg['sha'].items())
        plan=reg['plan']['tasks']
    d=W/('smoke'if smoke else 'validation');idx=0
    with closing(Client(TAG,d/f'client-{lane}-{time.time_ns()}.log'))as b,closing(port.Host('confirm1',math=False))as h,closing(port.Paired())as probe:
        h.paired=probe
        for item in plan:
            j=item['j'];z=item['z'];r=dev()[j];key=item['key']
            for k in range(item['count']):
                idx+=1
                if idx%n!=lane:continue
                for side,w in enumerate(item['arms']):
                    for m in ('TF' if (k+side)%2 else 'FT'):
                        path=d/f'{key}-{k}-{side}-{m}.gz'
                        if path.exists():continue
                        guard()
                        try:
                            a=execute(h,r,j,world(j,z,k if smoke else 100+k),w,z,b,m)
                            assert a['segment'][z]['board']==get(W/f'field/F-{j}.gz')['result']['log'][z]['state'][0]
                        except Exception:
                            a=dict(error=traceback.format_exc())
                            print('failure',key,k,m,a['error'][-550:],flush=True)
                        record(path,a)
                        if smoke or 'error'in a:print(key,m,side,a.get('result',{}).get('settled'),flush=True)
                        if 'error'in a:raise ValueError(a['error'])
                    same=[get(d/f'{key}-{k}-{side}-{m}.gz')['segment']for m in 'TF']
                    assert same[0]==same[1]
                print(key,k,now(),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='test':runset(0,1,True)
    else:runset(*map(int,sys.argv[1:]))
