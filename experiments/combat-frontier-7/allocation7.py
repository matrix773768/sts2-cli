"""Same-root counterfactuals. Synchronously price the union, expose only the chosen subset
to each comparison. The real path follows the designated unmasked arm (checked in a rerun).
Run this as an offline study. Do not time it as Plan."""
from play7 import *
import adaptive7
from passage7 import Watch,supply,agenda
import copy
PROFILES=('full','loose','mixed','fade','flat','gap','near','blind','weak')
class All(Watch):
    def select(self,v,records):
        # Bookkeeping for the regular arm.
        actual=super().select(v,records)
        self.tests={}
        for mode in PROFILES:
            alternate=copy.copy(self);alternate.cfg=dict(self.cfg,focus=mode)
            chosen=Watch.select(alternate,v,records)
            self.tests[mode]=dict(selection=chosen,hints=alternate.hints,rank=alternate.rates)
        assert self.tests[self.cfg['focus']]['selection']==actual
        assert all(len(x['selection'])==len(actual)for x in self.tests.values())
        return actual
    def more(self,indices,n,depth=1,domain=0,policy=0,cap=64,enum=3):
        if domain==2:
            indices=sorted({i for x in self.tests.values()for i in x['selection']})
        return super().more(indices,n,depth,domain,policy,cap,enum)
    def revise(self,x):
        order=x['job']['indices']
        for mode,trial in self.tests.items():
            indexes=trial['selection']
            sub=dict(x,job=dict(x['job'],indices=indexes),values=[x['values'][order.index(i)]for i in indexes])
            done=super().revise(sub)['done']
            trial.update(pick=done['pick'],values=done['values'])
        live=self.tests[self.cfg['focus']]
        end=self.finish(live['values'])
        assert end['done']['pick']==live['pick']
        end['done']['test']=json.loads(json.dumps(self.tests))
        # These unobserved-in-the-real-fight previews are diagnostic only.
        if self.hints:
            end['done']['view']=[dict(hp=t.get('hp'),bound=supply.native(t['bound'])if t.get('hp')is None and 'bound'in t else None)
                for t in self.first]
            end['done']['view']=json.loads(json.dumps(end['done']['view']))
        return end
def run(name,binary,group,variant,n='0'):
    guard(True);pulse('alloc'+name,True)
    pool=panel(group)
    if int(n):pool=pool[:int(n)]
    cfg=version(variant)
    assert cfg['focus']=='full' and cfg['units']>0
    adaptive7.Session=All
    with closing(launch(binary))as e:
        print(name,len(pool),flush=True)
        for i,(r,b)in enumerate(pool):
            run1(e,r,b,variant,cfg,W/name/variant/(r['id']+'.gz'))
            if i%20==0:
                print(i,flush=True);pulse('union'+name)
        log(H/'jobs'/(name+'.json'),dict(clock=pulse('end'+name),group=group,mode=variant,cfg=cfg,identity=e.identity()))
if __name__=='__main__':run(*sys.argv[1:])
