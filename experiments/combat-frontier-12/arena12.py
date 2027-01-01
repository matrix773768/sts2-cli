"""Balanced forward/reverse resident runs. P and TREE-10 each have their own process."""
from lab12 import *
from contextlib import ExitStack
import inspect
import isolate12
from source11 import matches7,ring7,h,play7
def roster(group):
    if group=='f6pilot':return read(W/'panels/pilot.gz')[:1]
    return read(W/f'panels/{group}.gz')
def worker(label,binary,group,side,options):
    matches7.guard=guard;matches7.state=lambda:guard(False)
    matches7.panel=roster;matches7.log=save;matches7.W=matches7.H=W
    if side=='E':
        import runtime12 as rt
        modes=options.split(',')
        matches7.version=rt.cfg
        def launch(tag):
            rt.init(modes)
            return rt.connect()
        def run(host,r,b,m,cfg,file):
            t=time.perf_counter_ns()
            x=rt.play(host,b,m)
            end=time.perf_counter_ns()
            x.update(inner7=x['wall'],outer7=end-t,wall=(end-t)/1e9)
            assert x['wall']+1e-7>=x['inner7']
            save(file,dict(case=r,b=b,mode=m,cfg=host.opts,result=x,offline=None))
            w=x['world']
            return [r['id'],m,round(x['wall'],6),w['settled'][0]['hp'],len(w['search_log'])]
        matches7.launch=launch;matches7.run1=run
    matches7.worker(label,binary,group,side,options)
def arena(label,group,rev='0'):
    guard()
    if group=='pilot' and label=='pricepilot':arms=['P','T','Plan','B12','E12','Extra2','Extra12','Extra18','Extra24']
    elif group=='pilot':arms=['P','T','Plan','Compat','B12','E12','Extra2','Extra5','Extra9']
    else:
        seal=read(W/'confirmed.json')
        arms=seal['arms'][group.rstrip('0123456789')]
        for k,v in seal['code'].items():assert digest(E/k)==v
    src=inspect.getsource(ring7.run)
    assert src.count("str(X/'ring7.py')")==1
    def pulse(s,*args):return guard(False)
    scope=dict(vars(ring7),pulse=pulse,panel=roster,X=E,W=W,H=W,log=save)
    exec(src.replace("str(X/'ring7.py')","str(X/'arena12.py')"),scope)
    scope['run'](label,'f8',group,','.join(arms),rev)
def prepare():
    import adapt11
    for g in ('pilot','short','hard'):
        cases=adapt11.cases(g)
        if g!='pilot':
            assert orjson.loads(orjson.dumps(cases))==read(old.H/f'panel-{g}.gz')
        save(W/f'panels/{g}.gz',cases)
        for j in range(2):save(W/f'panels/{g}{j}.gz',cases[j::2])
        print(g,len(cases))
def launch():
    for g,prefix,rev in [('hard','fw','0'),('hard','bw','1'),('short','sf','0'),('short','sb','1')]:
        with ExitStack()as ctx:
            jobs=[]
            for i in ('0','1'):
                guard()
                path=W/'cost'/f'{prefix}{i}.txt'
                out=ctx.enter_context(path.open('xb'))
                ps=subprocess.Popen([sys.executable,'-B','-u',__file__,'arena',prefix+i,g+i,rev],stdout=out,stderr=-2)
                print(g,prefix,i,ps.pid,flush=True)
                jobs.append(ps)
            codes=[p.wait()for p in jobs]
            assert not any(codes),codes
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
