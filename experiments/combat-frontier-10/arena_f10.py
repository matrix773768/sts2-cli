"""Interleave a new Joint arm with the original executable and matched references."""
from bridge_f10 import *
from net_f10 import Model,choose,encode,np
from flow10 import Flow,compute
from menus_f10 import make
import zlib,base64
EXE10=H/'build/f8/q3.exe'
from supply9 import estimate,EXE,Client,strata
import demand9,ring7 as ring,matches7 as matches,inspect
import play7
for host in (matches,play7,ring):host.W=W;host.H=H;host.D=D
assert matches.W==h.W==W and matches.H==h.H==H
MAIN=strata(16,4,2,4)
NETS=['N0','N1','N2']
BASIC=['P','T','Fast','Plan','Joint']+NETS
def readers():
    return {r['arm']:Model(r['key'],r)for r in get(H/'models1024.json')if r['seed']==0 and r['arm']in NETS}
def preload():
    verify('BASE')
    put(EXE10,(W9/'bin/q3.exe').read_bytes())
    log(H/'confirm.gz',get(H9/'confirm.gz'))
    dev=select('dev')
    seq=[{k:a for k,a in r.items()if k!='split'}for c in list(CELLS)+['1Weak','1Normal','2Weak','2Normal']
         for r in [r for r in dev if r['cell']==c][:2]]
    log(H/'pilot.gz',[[r,prefix(r)]for r in seq])
def cfg(m):
    if m in NETS:return dict(j.cfg('Plan'),neural10=m)
    if m.startswith('Add'):return dict(j.cfg('Extra'),more=int(m[3:]))
    return dict(j.cfg('Joint'),forecast9=True) if m=='Joint' else j.cfg(m)
class More(j.Joint):
    def plan(self):
        v=super().plan()
        d,s,k=v[0];v[0]=(d,s,k+self.cfg['more']-1)
        return v
class Forecast(j.Joint):
    def final(self,pick,scores,reason):
        a=f7.PhaseAware.final(self,pick,scores,reason)
        if self.special:return a
        ids=[i for i,v in enumerate(scores)if v is not None]
        if len(ids)<2:return a
        q=[{str(i):estimate(CLIENT,col[i],MAIN,'both',6000)for i in ids}for col in self.boards[:2]]
        v,d=j.combine(scores,pick,q)
        a['done'].update(pick=v,join8=dict(previous=pick,columns=q,differences=d))
        return a
class Score(j.Joint):
    def final(self,pick,scores,reason):
        a=f7.PhaseAware.final(self,pick,scores,reason)
        if len(self.words)<2:return a
        now=time.perf_counter_ns
        begin=now();arm=self.cfg['neural10']
        cols=[[short(c)for c in row]for row in self.boards[:2]]
        start=now();pipe=FLOW if arm=='N2'else CLIENT
        calls,miss,wire=pipe.calls,pipe.n,pipe.ns
        if arm=='N2':pack=compute(FLOW,cols)[0]
        elif arm=='N1':
            pack=[[dict(reason='cap',score=None)if 'error'in y else estimate(CLIENT,y,MAIN,'both',6000)for y in row]for row in cols]
        else:pack=None
        mid=now()
        obj=make(self.q,self.words,endpoints(self),cols,pack)
        x=np.concatenate(encode(obj),axis=1)
        end=now()
        out=models[arm](x)
        winner=choose(self.words,out)
        after=now()
        code=base64.b64encode(zlib.compress(x.tobytes(),1)).decode()
        a['done'].update(pick=winner,neural10=dict(previous=pick,arm=arm,words=self.words,vector=code,
             values=out.tolist(),calls=pipe.calls-calls,miss=pipe.n-miss,transfer_ns=pipe.ns-wire,
             pack_ns=start-begin,plan_ns=mid-start,features_ns=end-mid,network_ns=after-end,record_ns=now()-after))
        return a
def route(q,cfg,plan,lane):
    if cfg.get('neural10'):return Score(q,cfg,plan,lane)
    if cfg.get('more'):return More(q,cfg,plan,lane)
    if cfg.get('forecast9'):return Forecast(q,cfg,plan,lane)
    return j.route(q,cfg,plan,lane)
def connect(ctx):
    global CLIENT,FLOW,models
    models=readers()
    CLIENT=ctx.enter_context(closing(Client(EXE10)))
    FLOW=ctx.enter_context(closing(Flow()))
    # Same q3 executable, old wire for the off arm, no reading from the F8 data root.
    e=v.attach(ctx,EXE10)
    public7.dispatch=route
    return e
def panel(k):
    if k=='f6pilot':return get(H/'pilot.gz')[:1]
    assert k in ('pilot','confirm')
    return get(H/(k+'.gz'))
def worker(*args):
    matches.version=cfg;matches.panel=panel
    matches.guard=lambda start=False:guard(start)
    matches.state=lambda:guard(False)
    with ExitStack()as ctx:
        class Watch(ring.Watch):
            def close(self):pass
            def run(self,*a):
                j.SERVICE.memo.clear();CLIENT.memo.clear();FLOW.clear()
                return super().run(*a)
        matches.launch=lambda name:Watch(connect(ctx))
        matches.worker(*args)
def run(label,group,reverse):
    verify('PREDICT')
    modes=verify('FINAL')['modes']if group=='confirm'else BASIC+['Add2','Add5','Add10']
    src=inspect.getsource(ring.run)
    assert src.count("str(X/'ring7.py')")==1
    space=dict(vars(ring),pulse=tick,panel=panel,X=E,W=W,H=H)
    exec(src.replace("str(X/'ring7.py')","str(X/'arena_f10.py')"),space)
    space['run'](label,'f8',group,','.join(modes),reverse)
if __name__=='__main__':
    if sys.argv[1]=='worker':worker(*sys.argv[2:])
    elif sys.argv[1]=='preload':preload()
    else:run(*sys.argv[1:])
