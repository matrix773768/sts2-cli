"""C chooses among alternative uses of the NEXT visible hand, on fresh inner worlds.
Each selected action is evaluated on a sample unseen during its selection.
The network only ever receives complete C boundary boards."""
import math,orjson
from statistics import fmean
from decision7 import Confirm
from passage7 import choose

def params(name):
    a=name.split('_')
    if a[0]=='K':
        _,mode,style,units,gate,method,seed=a
        assert method in ('fixed','cross','random','mean')
        return dict(design='reopen',key=613473110+int(seed)*18000009281,restore=2,order='cash',policy=0,
             boost=2,roll=6,focus=mode,query='KD',units=int(units),gate=int(gate),weight=.6,
             style=int(style),decision=method)
    from mileage7 import params
    return params(name)
def dispatch(q,cfg,plan,lane):
    if cfg['design']=='reopen':return Decision(q,cfg,plan,lane)
    from mileage7 import dispatch
    return dispatch(q,cfg,plan,lane)
def crossfold(records,method):
    grid=records['inner']
    choices=[];rolls=[];base=[];train=[]
    for j,row in enumerate(grid):
        m=len(row);base.append(row[0]['score'])
        if m==1:choices.append(0);train.append([None]);rolls.append(row[0]['score']);continue
        assert len(grid)in (2,4)
        prior=[fmean(r[i]['score']for k,r in enumerate(grid)if k!=j)for i in range(m)]
        train.append(prior)
        k=max(range(m),key=lambda i:prior[i])
        if prior[k]<=prior[0]+.5:k=0
        if method=='fixed':k=0
        if method=='random':k=(j+records['turn'])%m
        choices.append(k)
        rolls.append(fmean(x['score']for x in row)if method=='mean'else row[k]['score'])
    records.update(choices=choices,train=train,hold=rolls,prior=fmean(base))
    return fmean(rolls)
def nested(job,msg,words,lane,method):
    assert job['depth']==1 and 300<=job['policy']<=331
    records=msg['columns'];ids=job['indices']
    assert len(records)==len(job['keys'])and all(len(t)==len(ids)for t in records)
    n=0
    cold=[];mapping={};references=[]
    def priced(x):
        if 'error'in x:
            assert x['error']=='cap'
            return
        if x['hp']is not None:
            x['score']=x['hp']
            if job['detail']<2:x.pop('bound',None)
            return
        b=x['bound'];assert not b.get('terminal')and b['hp']==x['c_hp'] and b['phase']=='PlayerTurnStart'
        key=orjson.dumps(b,option=orjson.OPT_SORT_KEYS)
        if key not in mapping:
            mapping[key]=len(cold);cold.append(dict(end=b))
        index=mapping[key];x['ref']=index
        references.append(x)
        if job['detail']<2:x.pop('bound')
    for row in records:
        for i,r in zip(ids,row,strict=True):
            n+=r['n']
            if 'tape'in r:assert r['tape'][:len(words[i])]==words[i]
            if 'recourse'not in r:
                assert r.get('hp')is not None or 'error'in r
                priced(r);continue
            assert r['hp']is None and 'c_hp'in r
            a=r['recourse']
            assert len(a['actions'])==len(set(a['actions']))==len(a['labels'])
            inner=0
            for trial in a['inner']:
                for k,x in zip(a['actions'],trial,strict=True):
                    if 'tape'in x:assert x['tape'][0]==k
                    inner+=x['n'];priced(x)
                    if 'error'in x:r['error']='cap'
            assert inner==a['work']
            n+=inner;r['outer']=r['n'];r['n']+=inner
    prices=lane.score(dict(c_menu=cold,deck=msg['deck']))[1]if cold else []
    assert len(prices)==len(cold)and all(math.isfinite(x)for x in prices)
    for x in references:x['score']=prices[x['ref']]
    finals=[];evidence=[]
    for i in range(len(ids)):
        col=[t[i]for t in records]
        for r in col:
            if 'error'not in r and 'recourse'in r:
                r['score']=crossfold(r['recourse'],method)
        finals.append(None if any('error'in x for x in col)else fmean(x['score']for x in col))
        evidence.append(col)
    return dict(job=job,values=finals,evidence=evidence,n=n,cCount=len(references),
         source=[['new',x['ref']]for x in references])
class Decision(Confirm):
    def plan(self):
        k=max(1,round(self.cfg['units']*len(self.population)/len(self.focus)))
        return [(1,self.cfg['style'],k)]
    def update(self,msg):
        if self.job['policy']<300:return super().update(msg)
        x=nested(self.job,msg,self.words,self.lane,self.cfg['decision'])
        self.steps.append(x);self.job=None
        return self.proceed(x)
    def confirm(self):
        scores=[None]*len(self.words)
        original=self.provisional
        for i,new in zip(self.focus,self.steps[-1]['values'],strict=True):
            if new is not None:scores[i]=.2*self.net[i]+.35*self.rollout[i]+.45*new
        if scores[original]is None or scores[0]is None:
            return self.final(original,self.pooled,'incomplete')
        pick=choose(scores,self.cfg['margin'])
        if pick and pick!=original and scores[pick]<scores[original]+.35:pick=original
        return self.final(pick,scores,'contest')
