"""F5 inference and transport, with one new menu/price callback.
The compatibility path has mode=0 and cannot call either callback.
"""
from lab_f6 import *
import policy_f6 as policy

class Engine(host5.Host):
    def __init__(self,tag):
        def router(fn,**kw):
            wrapped=bind(fn,**kw)
            assert fn.__name__=='respond'
            def respond(obj,q):
                if 'frontier6'not in q:return wrapped(obj,q)
                data=q['frontier6']
                assert self.opts['mode']>0
                if data['type']=='menu':
                    self.current=policy.menu(data,self.opts)
                    return self.current
                assert data['type']=='price'
                result=policy.value(data,self.current,self.engine.lanes[self.pricer],self.opts)
                self.current=None
                return result
            return respond
        host5.bind=router
        super().__init__(tag)
    def run(self,b,config,offline=None):
        self.opts=opts=policy.BASE|config
        self.pricer=('B40'if b['act']==1 else self.live.W)if b['room']in ('Boss','Elite')else 'JB'
        self.current=None
        host5.PC=PC|dict(f6=opts)
        x=self.fight(b,0,False,offline)
        w=x['world']
        assert all(('f6'in row)==bool(opts['mode'])for row in w['search_log'])
        assert all(row['stats']['steps']<=opts['limit'] for row in w['search_log'])
        assert all(k.startswith(self.pricer+'/')for k in w['por']['cHead'])
        return x
def load_cases(name):
    return get((HOST if (HOST/(name+'.gz')).is_file()else SEA)/(name+'.gz'))
def do(e,r,b,arm,cfg,target,forced=None):
    start=tick()
    try:
        result=e.run(b,cfg,forced)
        w=result['world']
        z=dict(case=r,b=b,result=result,mode=arm,cfg=e.opts,offline=forced)
        record(target,z)
        return [round(result['wall'],4),w['settled'][0]['hp'],len(w['search_log']),
            sum(int(l.get('f6',{}).get('pick',0)>0)for l in w['search_log'])]
    except Exception as exc:
        record(target.with_suffix('.fail'),dict(id=r['id'],arm=arm,elapsed=tick()-start,exception=str(exc)[:400]))
        raise
def run(tag,name,group,modes,only=None):
    cases=[(r,b)for r,b in load_cases(group)if not only or r['id']in only]
    assert cases
    with closing(Engine(tag))as e:
        print('loaded',e.load/1e9,flush=True)
        for r,b in cases:
            for mode,cfg in modes.items():
                result=do(e,r,b,mode,cfg,W/name/mode/(r['id']+'.gz'))
                print(mode,r['id'],*result,flush=True)
        record(HOST/(name+'.json'),e.identity())
if __name__=='__main__':
    tag,name,group,which,*ids=sys.argv[1:]
    opts=dict(C={},N=dict(mode=2),A=dict(mode=1),R={},D=dict(mode=2,detail=True,audit=True),B=dict(limit=320))
    run(tag,name,group,{k:opts[k]for k in which},ids)
