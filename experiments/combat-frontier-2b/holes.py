"""Keep technical failures missing. Complete other promises on their assigned frozen tickets."""
from scope_read import *
import traceback
def recover(label):
    start()
    spec=data('recheck/'+label+'.gz')
    assert spec['exe']==binary('reval')
    with closing(port.Host('reval'))as h,closing(port.Paired())as probe:
        h.paired=probe
        for p in (OUT/'fail'/label).glob('*.gz'):
            key=f'partial/{label}/{p.name}'
            if (OUT/key).exists():continue
            u=be.read(p);g=spec['cases'][u['j']]
            assert u['ticket']==ticket(label,g,u['col'])
            r=g['r'];off=g['at'];word0=g['paths'][0];root=port.base(r,h.probe)
            b=probe(**port.req(r),actions=g['prefix'],init=True)[-1]['board']
            issues=[u['idx']];vals=u['runs']
            for j in u['order']:
                if vals[j]or j in issues:continue
                w=g['paths'][j]
                opt=dict(at=off,ticket=u['ticket'])
                if j:opt.update(rule=dict(mode='reprice',at=off,anchor=word0,word=w))
                v=port.run(h,root,r,opt,False)['result']
                assert strip(point(v,off))==g['prior']
                assert v['tape'][:off+len(w)]==g['prefix']+w
                if j:assert point(v,off)['resource']==dict(status='bound',committed=w)
                vals[j]=v
            assert len({v['public']for v in vals if v})==1
            put(key,dict(failure=digest(p),exe=binary('reval'),runs=vals,missing=issues,ticket=u['ticket'],max_hp=b['max_hp']))
            print(key,issues,[v['settled']if v else None for v in vals])
if __name__=='__main__':recover(sys.argv[1])
