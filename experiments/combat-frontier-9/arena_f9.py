"""Interleave a new Joint arm with the original executable and matched references."""
from host9 import *
from supply9 import estimate,EXE,Client,strata
import demand9,ring7 as ring,matches7 as matches,inspect
import play7
for host in (matches,play7,ring):host.W=W;host.H=H;host.D=D
assert matches.W==h.W==W and matches.H==h.H==H
MAIN=strata(16,4,2,4)
MODES=['P','T','Plan','Joint','Both','Add10']
def cfg(m):
    if m.startswith('Add'):return dict(j.cfg('Extra'),more=int(m[3:]))
    return dict(j.cfg('Joint'),forecast9=True) if m=='Both' else j.cfg(m)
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
def route(q,cfg,plan,lane):
    if cfg.get('more'):return More(q,cfg,plan,lane)
    if cfg.get('forecast9'):return Forecast(q,cfg,plan,lane)
    return j.route(q,cfg,plan,lane)
def connect(ctx):
    global CLIENT
    CLIENT=ctx.enter_context(closing(Client()))
    # Same q3 executable, old wire for the off arm, no reading from the F8 data root.
    e=attach(ctx,EXE)
    public7.dispatch=route
    return e
def panel(k):
    if k=='lab':return [v for c in CELLS for v in [q for q in subset('lab') if q[0]['cell']==c][:3]]
    if k=='f6pilot':return subset('pilot')[:1]
    if k=='pilot':return subset('pilot')
    assert k=='confirm';return get(H/'confirm.gz')
def worker(*args):
    matches.version=cfg;matches.panel=panel
    matches.guard=lambda start=False:guard(start)
    matches.state=lambda:guard(False)
    with ExitStack()as ctx:
        class Watch(ring.Watch):
            def close(self):pass
            def run(self,*a):
                j.SERVICE.memo.clear();CLIENT.memo.clear()
                return super().run(*a)
        matches.launch=lambda name:Watch(connect(ctx))
        matches.worker(*args)
def run(label,group,reverse):
    verify('FINAL' if group=='confirm'else 'BASE')
    src=inspect.getsource(ring.run)
    assert src.count("str(X/'ring7.py')")==1
    space=dict(vars(ring),pulse=tick,panel=panel,X=E,W=W,H=H)
    exec(src.replace("str(X/'ring7.py')","str(X/'arena_f9.py')"),space)
    space['run'](label,'f8',group,','.join(MODES if group!='lab' else ['P','T','Both','Joint','Plan','Extra','Add4','Add8']),reverse)
if __name__=='__main__':
    if sys.argv[1]=='worker':worker(*sys.argv[2:])
    else:run(*sys.argv[1:])
