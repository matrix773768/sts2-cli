"""Offline frozen-pair measurement. The source record nominates both words before fresh draws.
No continuation from the forced job is counted as autonomous evidence."""
from pairs7 import *
from play7 import launch
import adaptive7
from tactical7 import Reuse

def packages(s):
    return [tuple(map(int,v.split('-')))for v in s.split(',')]
class Offline(Reuse):
    def candidates(self):
        global frozen
        assert self.q['step']==frozen['j']
        pool=super().candidates()
        assert all(word in pool['words']for word in frozen['words'])
        self.orders=[]
        for policy,depth,total,detail in stages:
            assert total<=256
            self.orders.append(dict(keys=[[ticket(frozen['index'],k,family),None]for k in range(total)],
                depth=depth,policy=policy,full=self.cfg['full'],detail=detail,cap=256,
                indices=[pool['words'].index(w)for w in frozen['words']]))
        return pool
    def begin(self):
        if len(self.steps)==len(self.orders):return self.end(0)
        self.job=self.orders[len(self.steps)]
        return dict(request=self.job)
    def proceed(self,x):
        return self.begin()
class Ignore:
    def __init__(self,q):
        assert q['step']>frozen['j']
        self.offer=dict(words=[q['old']],kinds=['incumbent'],witness=[None],done=dict(pick=0,steps=[]))
def isolate(q,cfg,plan,lane):
    return Offline(q,cfg,plan,lane)if q['step']==frozen['j']else Ignore(q)
def run(name,binary,label,bank,spec='0-0-96-0,2-0-96-0,6-0-96-0',full='0',n='0',offset='0'):
    global stages,family,frozen
    guard(True);pulse('init'+name,True)
    rows=load(label)[int(offset):];rows=rows[:int(n)]if int(n)else rows
    family=int(bank)
    adaptive7.Session=isolate
    config=adaptive7.config('Push')|dict(fixed=True,full=bool(int(full)))
    with closing(launch(binary))as e:
        print(name,'ready',len(rows),flush=True)
        samples=0;went=0
        for item,r,b in rows:
            i=item['index'];frozen=item;stages=packages(spec)
            stages=stages[i%len(stages):]+stages[:i%len(stages)]
            if i%2:stages.reverse()
            before=tick()
            x=e.run(b,config,dict(audit_force=item['prefix']))
            w=x['world'];first=w['search_log'][0]
            assert first['step']==item['j']
            assert first['f6']['shadow']==0
            log0=first['f6']
            results=log0['result7']['steps']
            assert len(results)==len(stages)<=12
            for s,cost in zip(results,log0['network7'],strict=True):
                s['time']=cost
                assert [log0['offer']['words'][k]for k in s['job']['indices']]==item['words']
                assert all(q.get('error')in (None,'cap')for col in s['evidence']for q in col)
                samples+=cost[0][1]
                went+=s['n']
            log(W/name/f'{i:04}.gz',dict(item=item,measurements=results,clock=tick()-before))
            if i%20==0:
                print(i,samples,went,flush=True);pulse('rank'+name)
        log(H/'jobs'/(name+'.json'),dict(clock=pulse('end'+name),label=label,family=bank,jobs=spec,config=config,
            count=len(rows),methods=packages(spec),trials=samples,actions=went,engine=e.identity()))
if __name__=='__main__':run(*sys.argv[1:])
