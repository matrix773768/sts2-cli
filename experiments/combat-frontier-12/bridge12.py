"""Extra trials are independent peer jobs on the existing native simulator.
Neither outcome labels nor an offline action predictor can enter the leaf callback.
"""
from lab12 import *
import adapt11 as a
import net12 as net
import adaptive7, balance7
from contextlib import ExitStack
def hashboard(b):return hashlib.sha256(orjson.dumps(b,option=orjson.OPT_SORT_KEYS)).hexdigest()
class Extra(a.Leaf):
    def update(self,msg):
        if self.job['depth']==1 and self.cfg.get('f12sim'):
            if not hasattr(self,'original'):
                self.original=msg
                self.experiment=dict(self.job,pack7=False,full=True,detail=0,
                    keys=adaptive7.tickets(self.q,self.cfg,1,12031,0),policy=0)
                assert not set(x[0]for x in self.experiment['keys'])&set(x[0]for x in self.job['keys'])
                self.experiment.pop('pack7',None)
                return dict(request=self.experiment)
            if not hasattr(self,'extra'):
                self.extra=msg['columns'][0]
                return dict(request=dict(self.experiment,depth=2,cap=224))
            trials={}
            key=self.experiment['keys'][0][0]
            for j,(x,y) in enumerate(zip(self.extra,msg['columns'][0],strict=True)):
                if x.get('error')or y.get('error')or 'bound' not in x or x['hp']is not None:continue
                c=x['bound'];hp=y['hp']if y['hp']is not None else y['bound']['hp']
                adr=hashboard(c)
                trials.setdefault(adr,dict(state=adr,key=key,index=j,hp=hp,terminal=y['hp']is not None,
                      steps=y['n'],arrival=x['n'],origin='C1',policy='por0',depth=1,unit='HP',stream='sim12'))
                if self.cfg.get('collect12'):samples.append((c,trials[adr]))
            if self.net11 is not None:self.net11.trials=trials
            a.stats['Ejobs']+=2;a.stats['Erows']+=len(trials)
            a.stats['Esteps']+=sum(x['n']for x in self.extra+msg['columns'][0])
            msg=self.original
        return super().update(msg)
samples=[]
def connect():
    host=a.connect()
    a.public7.dispatch=dispatch
    return host
def dispatch(q,cfg,plan,lane):
    if cfg.get('trace11'):return Extra(q,cfg,plan,lane)
    return a.j.route(q,cfg,plan,lane)
def collect(g,part='0',stride='1',limit='0'):
    guard()
    src=sorted((W/f'natural/{g}').glob('*.gz'),key=lambda p:sig([12031,'evidence',p.stem]))
    rows=[]
    db=read(old.H/'index.json')
    for i,p in enumerate(src[:int(limit) or None]):
        dst=W/f'external/{g}'/p.name
        if dst.exists()or i%int(stride)!=int(part):continue
        r=db[p.stem]
        assert r['split']==g
        rows.append((r,a.entry(r),dst))
    t=time.monotonic()
    with closing(connect())as host:
        for j,(r,b,dst)in enumerate(rows):
            samples.clear();a.start('Adapter');guard(False)
            x=host.run(b,dict(a.config('Adapter'),f12sim=True,collect12=True))
            z=x['world']
            save(dst,dict(k=r['id'],tape=z['tape'],records=samples,stats=dict(a.stats),wall=x['wall']))
            if j%16==0:print(g,j,len(samples),time.monotonic()-t,flush=True)
        assert not host.identity()['denied']
def audit(g):
    totals=Counter()
    for p in sorted((W/f'external/{g}').glob('*')):
        d=read(p);ref=read(W/f'natural/{g}'/p.name)
        assert d['tape']==ref['tape'],p
        mc={hashboard(v['c'])for v in ref['records']}
        extra={s['state']for c,s in d['records']}
        assert all(hashboard(c)==s['state'] for c,s in d['records'])
        totals.update(battles=1,seconds=d['wall'],eligible=len(mc),extra=len(extra),matched=len(mc&extra))
    print(g,totals)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
