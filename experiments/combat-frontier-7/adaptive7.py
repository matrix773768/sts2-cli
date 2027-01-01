"""Production session exchange. No access to actual future state, historical cases or other selectors."""
import policy_f6 as base
import menus7 as make
import math
from statistics import fmean

def config(name):
    options=dict(mode=2,market=True,design='fast')
    if name in ('F0','F0full','F0trace','F0lite'):
        return options|dict(full=name in ('F0full','F0trace'),trace=2 if name in ('F0trace','F0lite')else 0)
    from tactical7 import params
    return options|params(name)

def tickets(q,cfg,n,domain=0,enumerate_max=3):
    hidden=sum(k[1]for k in q['board']['bag'])
    per=math.factorial(hidden)if 1<hidden<=enumerate_max else 1
    ticket=cfg['key']+q['step']*100003+domain*10000000019
    return [[ticket+(i//per)*1794329,i%per if per>1 else None]for i in range((n+per-1)//per*per)]

def aggregate(job,msg,words,lane):
    """All leaves use an HP-at-settlement scale. A settlement overrides the boundary."""
    order=job['indices']
    results=msg['columns']
    assert len(results)==len(job['keys'])and all(len(c)==len(order)for c in results)
    ends=[];n=0
    for a,idx in enumerate(order):
        for row in results:
            r=row[a];n+=r['n']
            if r.get('error'):
                assert r['error']=='cap'
                continue
            assert r['n']>=len(words[idx])
            if 'tape'in r:assert r['tape'][:len(words[idx])]==words[idx]
            if r['hp']is None:
                b=r['bound']
                assert job['depth']>0 and b['phase']=='PlayerTurnStart'and not b['terminal']and b['hp']==r['c_hp']
                ends.append(dict(end=b))
    scores=iter(lane.score(dict(c_menu=ends,deck=msg['deck']))[1]if ends else [])
    values=[];evidence=[]
    for a,idx in enumerate(order):
        col=[]
        for row in results:
            r=row[a].copy()
            if not r.get('error'):
                r['score']=next(scores)if r['hp']is None else r['hp']
                assert math.isfinite(r['score'])
                if job['detail']<2:r.pop('bound',None)
            col.append(r)
        values.append(None if any('error'in r for r in col)else fmean(r['score']for r in col))
        evidence.append(col)
    assert next(scores,None)is None
    return dict(job=job,values=values,evidence=evidence,n=n,cCount=len(ends))

def rank(values,margin):
    valid=[i for i,v in enumerate(values)if v is not None]
    best=max(valid,key=lambda i:values[i])if valid else 0
    return best,(best if values[0]is not None and values[best]-values[0]>margin else 0)
class Exchange:
    def __init__(self,q,cfg,plan,lane):
        self.q=q;self.cfg=cfg;self.lane=lane
        self.rows,self.scores=make.frozen_menu(q,plan)
        self.steps=[];self.job=None
        self.offer=self.candidates()
        self.words=self.offer['words']
        self.offer.update(self.begin())
    def candidates(self):
        return base.menu(self.q,self.cfg)
    def more(self,indices,n,depth=1,domain=0,policy=0,cap=64,enum=3):
        assert self.job is None
        self.job=dict(keys=tickets(self.q,self.cfg,n,domain,enum),indices=list(indices),depth=depth,
            policy=policy,cap=cap,full=self.cfg.get('full',False),detail=self.cfg.get('trace',0))
        return dict(request=self.job)
    def end(self,pick,**kw):
        return dict(done=dict(pick=pick,steps=self.steps,**kw))
    def begin(self):
        if len(self.words)==1:return self.end(0)
        return self.more(range(len(self.words)),self.cfg['samples'])
    def update(self,msg):
        x=aggregate(self.job,msg,self.words,self.lane)
        self.steps.append(x)
        self.job=None
        return self.proceed(x)
    def proceed(self,x):
        best,pick=rank(x['values'],self.cfg['margin'])
        return self.end(pick,raw=best,values=x['values'])
def Session(q,cfg,plan,lane):
    if cfg['design']=='fast':return Exchange(q,cfg,plan,lane)
    from tactical7 import dispatch
    return dispatch(q,cfg,plan,lane)
