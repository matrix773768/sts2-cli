"""Run frozen independent reference processes and an interleaved public challenger."""
from evidence11 import *
import inspect
def version(name):
    if name.startswith('Extra'):return dict(config('Adapter'),roll=6+int(name[5:]))
    return config(name)
def roster(group):
    if group=='f6pilot':return get(H/'panel-pilot.gz')[:1]
    return get(H/f'panel-{group}.gz')
def worker(label,binary,group,side,order):
    matches7.guard=guard;matches7.state=lambda:guard(False)
    matches7.panel=roster;matches7.version=version
    class Watch(ring7.Watch):
        def run(self,b,cfg,offline=None):
            m=cfg.get('base11')or cfg.get('leaf')or 'Plan'
            start(m)
            rec=super().run(b,cfg,offline)
            rec['f11']=dict(stats);rec['models11']={k:dict(v.counts)for k,v in engines.items() if v.counts}
            return rec
    def launch(tag):
        preload([k for k in ['KB','KA','K0']if k in order.split(',')])
        if 'PlanE'in order:load_e()
        return Watch(connect())
    matches7.launch=launch
    matches7.worker(label,binary,group,side,order)
def arena(label,group,reverse='0'):
    if group=='pilot':
        arms=['P','T','Compat','PNew','Plan','KB','All','PlanE','Extra2','Extra5','Fast']
        if not(H/'panel-pilot.gz').exists():log(H/'panel-pilot.gz',cases(group))
    else:
        lock=verify('CONFIRM')
        arms=lock[group]
    src=inspect.getsource(ring7.run)
    assert src.count("str(X/'ring7.py')")==1
    scope=dict(vars(ring7),pulse=tick,panel=roster,X=E,W=W,H=H)
    exec(src.replace("str(X/'ring7.py')","str(X/'arena11.py')"),scope)
    scope['run'](label,'f8',group,','.join(arms),reverse)
if __name__=='__main__':
    if sys.argv[1]=='worker':worker(*sys.argv[2:])
    else:arena(*sys.argv[1:])
