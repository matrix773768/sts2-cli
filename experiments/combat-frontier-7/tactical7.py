"""Public-state price reuse and paired conditional evidence. No generator can commit a hidden suffix."""
from adaptive7 import Exchange,rank,aggregate
import menus7 as make
import orjson
from statistics import fmean
def params(name):
    if name in ('Reuse','Half','Restore','Thin'):
        return dict(design='reuse',samples=2 if name in ('Half','Thin')else 4,restore=2 if name=='Restore'else 0,
                    trim=name=='Thin',order='cash')
    if name in ('Fight','Prior','Push','Round','Hunt','Dual'):
        return dict(design='early',samples=4,restore=2 if name in ('Push','Hunt','Dual') else 0,order='cash',
            roll=6,depth=2 if name=='Round'else 0,weight=1 if name=='Fight'else 0.6,all=name in ('Fight','Prior','Push','Round'),
            confirm=10 if name=='Dual'else 0)
    from horizon7 import params
    return params(name)
def dispatch(q,cfg,plan,lane):
    if cfg['design']=='reuse':return Reuse(q,cfg,plan,lane)
    if cfg['design']=='early':return Early(q,cfg,plan,lane)
    from horizon7 import dispatch
    return dispatch(q,cfg,plan,lane)
class Reuse(Exchange):
    def candidates(self):
        o=make.compose(self.q,self.cfg,(None,self.rows,self.scores))
        if self.cfg.get('trim'):
            keep=[i for i,k in enumerate(o['kinds'])if k!='legacy'or not self.rows]
            for k in ('words','kinds','witness'):o[k]=[o[k][i]for i in keep]
        return o
    def update(self,msg):
        store={};cache=[];links=[]
        def key(b):return orjson.dumps(b,option=orjson.OPT_SORT_KEYS)
        if self.job['depth']>0:
            for j in self.job['indices']:
                path=self.words[j]
                if self.rows and path in self.q['routes']:
                    i=self.q['routes'].index(path)
                    store.setdefault(key(self.rows[i]['end']),('C',i,self.scores[i]))
        inner=self.lane
        class Dedup:
            def score(o,data):
                pool=[]
                for r in data['c_menu']:
                    k=key(r['end'])
                    if k not in store:
                        store[k]=('new',len(pool),None)
                        pool.append(r)
                    flag,i,v=store[k]
                    links.append([flag,i]);cache.append(v)
                scores=inner.score(dict(data,c_menu=pool))[1]if pool else []
                return None,[scores[links[i][1]]if t is None else t for i,t in enumerate(cache)]
        x=aggregate(self.job,msg,self.words,Dedup())
        if links:x['source']=links
        self.steps.append(x);self.job=None
        return self.proceed(x)

class Early(Reuse):
    """Deliberately broad diagnostic. Keep the incumbent among finalists."""
    def proceed(self,x):
        cfg=self.cfg
        if len(self.steps)==1:
            self.shallow=x['values'];self.raw,self.initial=rank(self.shallow,cfg['margin'])
            if self.shallow[0]is None:return self.end(0,reason='incomplete')
            if any(all(r.get('hp',0)and r['hp']>0 for r in col)for col in x['evidence']):
                return self.end(self.initial,reason='win',values=self.shallow)
            self.focus=[i for i,v in enumerate(self.shallow)if v is not None]
            if not cfg['all']:
                self.focus.sort(key=lambda i:self.shallow[i],reverse=True)
                self.focus=[0]+[i for i in self.focus if i and self.shallow[i]+9>=self.shallow[self.raw]][:3]
            if len(self.focus)<2:return self.end(self.initial,reason='alone',values=self.shallow)
            return self.more(self.focus,cfg['roll'],cfg['depth'],domain=1,cap=224,enum=1)
        def decide(x,choices):
            result=[None]*len(self.words)
            weight=cfg['weight']
            for i,v in zip(choices,x['values'],strict=True):
                if v is not None:result[i]=weight*v+(1-weight)*self.shallow[i]
            return result,rank(result,cfg['margin'])[1]if result[0]is not None else self.initial
        if len(self.steps)==2:
            self.adjusted,self.nominate=decide(x,self.focus)
            if not cfg['confirm']or self.nominate==self.initial:
                return self.end(self.nominate,initial=self.initial,values=self.adjusted)
            self.challenge=list(dict.fromkeys([0,self.initial,self.nominate]))
            return self.more(self.challenge,cfg['confirm'],cfg['depth'],domain=2,cap=224,enum=1)
        revised,pick=decide(x,self.challenge)
        return self.end(pick,initial=self.initial,nominate=self.nominate,trial=self.adjusted,values=revised)
