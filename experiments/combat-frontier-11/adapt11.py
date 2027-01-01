"""Plan sees a leaf oracle. No callbacks into the offline witness builder."""
from source11 import *
import tactical7,inspect
from contextlib import ExitStack
import numpy as np
from collections import Counter
def cases(g):
    pool=records('dev' if g in ('wire','pilot') else 'battle')
    cells=list(CELLS)+['1Weak','1Normal','2Weak','2Normal']
    if g in ('wire','pilot'):pool=[v for c in cells for v in [r for r in pool if r['cell']==c][:2]]
    if g=='hard':pool=[r for r in pool if r['cell']in CELLS]
    if g=='short':pool=[v for c in cells[4:] for v in [r for r in pool if r['cell']==c][:16]]
    return [(r,entry(r))for r in pool]
def watch(host):
    for name,ln in host.engine.lanes.items():
        original=ln.score
        def price(q,old=original,key=name,layer=ln):
            rows=q['c_menu']
            stats['prior_batches']+=1;stats['prior_rows']+=len(rows)
            if replace_base[0] is None:return old(q)
            import pipeline
            ends=[r['end'] for r in rows]
            vals=replace_base[0].prices(ends,q['deck'],0)
            # Second-act local tie head consumes W40 penultimate activations via a hook.
            # Supply only that trunk, replacing its last projection for this call.
            if key==host.live.W and q.get('act')==2 and q.get('room') in ('Boss','Elite'):
                last=layer.sc.model.head[-1]
                forward=last.forward
                netloss=[e['hp']-v for e,v in zip(ends,vals)if not e.get('terminal')]
                def emit(x):
                    assert x.shape[0]==len(netloss)
                    return x.new_tensor(netloss).reshape(-1,1)
                try:
                    last.forward=emit
                    _,check=old(q)
                    assert np.allclose(check,vals,rtol=0,atol=.00005)
                    stats['tie_trunk']+=len(netloss)
                finally:last.forward=forward
            return pipeline.selected(vals,ends),vals
        ln.score=price
    return host
replace_base=[None]
stats=Counter()
details=[]
def connect():
    # W/H read fences in F5-F10 stay enabled. Load models and panels before the driver.
    deny=tuple(os.path.normcase(str(p)+os.sep)for p in (OLDW,OLDH))
    base=h.host5.Fence.hook
    def restricted(self,event,args):
        if event=='open' and isinstance(args[0],str)and os.path.normcase(os.path.abspath(args[0])).startswith(deny):self.fail('history10')
        return base(self,event,args)
    h.host5.Fence.hook=restricted
    engine=watch(n.start())
    public7.dispatch=dispatch
    return engine
engines={}
def pick(cfg):
    name=cfg.get('leaf')
    if name=='NB':return 'KB' if not stats['regular']else None
    if name=='BN':return None if not stats['regular']else 'KB'
    return name
def dispatch(q,cfg,plan,lane):
    if cfg.get('trace11'):return Leaf(q,cfg,plan,lane)
    return j.route(q,cfg,plan,lane)
def config(m):
    if m in ('Fast','Plan'):return j.cfg(m)
    if m in ('Compat','PNew'):return dict(mode=0,base11=m)
    return dict(j.cfg('Plan'),trace11=True,leaf=None if m in ('Adapter','Extra')else m)
def start(m):
    details.clear();stats.clear()
    for net in engines.values():net.reset()
    replace_base[0]=engines.get('KB') if m in ('PNew','All')else None
def run(host,b,m,off=None,save=False):
    start(m)
    x=host.run(b,config(m),off)
    x['f11']=dict(stats)
    x['models11']={k:dict(v.counts)for k,v in engines.items() if v.counts}
    if save:x['trace11']=list(details)
    return x
class Leaf(j.Joint):
    def __init__(self,q,cfg,plan,lane):
        self.label=pick(cfg)
        self.net11=engines['KB' if self.label=='All' else self.label]if self.label else None
        self.record=dict(step=q['step'],arm=self.label,stages=[])
        details.append(self.record)
        super().__init__(q,cfg,plan,lane)
        self.record['words']=self.words
    def plan(self):
        seq=super().plan()
        if self.cfg.get('extra11'):
            a,b,c=seq[0];seq[0]=a,b,min(180,c+self.cfg['extra11'])
        return seq
    def update(self,msg):
        dep=self.job['depth']
        oldrows=self.rows
        lane=self.lane
        if self.net11 and dep:
            # Prevent reuse of proposal prices in the KB/KA/K0 leaves.
            # Dedup within this price batch still applies.
            self.rows=[]
            nn=self.net11
            class Service:
                def score(_,q):
                    ends=[r['end']for r in q['c_menu']]
                    return None,nn.prices(ends,q['deck'],dep)
            self.lane=Service()
        try:answer=super().update(msg)
        finally:self.rows,self.lane=oldrows,lane
        a=self.steps[-1]
        stats['C'+str(dep)]+=a['cCount']
        stats['visits'+str(dep)]+=len(msg['columns'])*len(a['values'])
        stats['reuse'+str(dep)]+=sum(k=='C'for k,i in a.get('source',[]))
        self.record['stages'].append([dep,a['job']['indices'],a['values']])
        return answer
    def final(self,i,s,why):
        stats['regular']+=1
        self.record.update(pick=i,scores=s,base=self.provisional,focus=self.focus,reason=why)
        return super().final(i,s,why)
def wire():
    sample=cases('wire')
    results=[]
    with closing(connect())as host:
        import pipeline
        print(pipeline.__file__,flush=True)
        for i,(r,b)in enumerate(sample):
            pair=[]
            for m in ('Plan','Adapter'):
                x=run(host,b,m,save=True)
                w=x['world']
                pair.append((h.sig(truth7.semantic(dict(case=r,b=b,mode='Plan',cfg=j.cfg('Plan'),result=x))),x))
            assert pair[0][0]==pair[1][0],r['id']
            store(W/f"wire/{r['id']}.gz",dict(r=r,b=b,pair=pair))
            results.append(dict(id=r['id'],cell=r['cell'],hp=w['settled'][0]['hp'],steps=len(w['tape']),s=pair[0][1]['wall'],adapter=x['wall'],sha=pair[0][0],c=x['f11']))
            print(r['id'],results[-1]['s'],x['f11'],flush=True)
        assert not host.identity()['denied']
    log(H/'wire.json',results)
if __name__=='__main__':wire()


