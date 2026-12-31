"""Only the physical driver gets a seed and a natural prefix. No original P selector."""
from hub5 import *
from exchange5 import exchange,strict
from time import perf_counter_ns as tick
def binary(tag):
    d=HOST/('clean'if tag.startswith('cold')else'build')/tag
    if not d.exists():d=ASSETS/d.relative_to(HOST)
    p=d/'f5.exe';h=get(d/'pin.json')['sha']
    assert h==digest(p)and h!=LOCK['binary']['sha256']
    return dict(path=p.relative_to(A).as_posix(),bytes=p.stat().st_size,sha256=h)
class Fence:
    def __init__(self):
        self.denied=Counter()
        self.tests=Counter()
        self.loaded=set()
        self.activity=Counter()
        sys.addaudithook(self.hook)
    def fail(self,kind):
        self.denied[kind]+=1
        raise PermissionError('reference isolation: '+kind)
    def reject(self,*a,**kw):self.fail('entry')
    def hook(self,event,args):
        if event not in ('open','subprocess.Popen')or type(args[0])is not str:return
        fn=os.path.normcase(os.path.abspath(args[0]))
        if event=='open'and args[1]and any(m in args[1]for m in 'xwa'):return
        if fn==os.path.normcase(str(BIN)):self.fail('binary')
        if any(fn.startswith(os.path.normcase(str(k)+os.sep))for k in (ARCH,W))or 'combat-tree-8-night\\run01\\p2'in fn:self.fail('records')
        for root in {ASSETS,HOST}:
            if fn.startswith(os.path.normcase(str(root)+os.sep))and not any(
                fn.startswith(os.path.normcase(str(root/k)))for k in ('build\\','clean\\','hosts\\f5-')):
                self.fail('external-records')
        if fn.startswith(os.path.normcase(str(A)+os.sep)):
            self.loaded.add(fn)
    def test(self,c):
        for o,k in [(pv.Verify,'original'),(pv.Verify,'battle'),(pv.h.Reference,'battle'),(c,'battle'),(c.eng,'battle'),
                    (c.poentry,'battle'),(c.lab,'full'),(c.eng,'cut')]:
            if hasattr(o,k):setattr(o,k,self.reject)
        for f in (c.battle,c.poentry.battle,pv.Verify.original,lambda:open(W/'inputs.json','rb'),lambda:open(BIN,'rb')):
            try:f()
            except PermissionError:continue
            raise AssertionError('trap missed')
        self.tests=self.denied.copy()
        assert self.tests==Counter(entry=3,binary=1,records=1)
        self.denied.clear()

class Host:
    def __init__(self,tag):
        start=tick()
        guard(True);setup()
        sys.path.insert(0,str(X.parent/'combat-kernel-1'))
        import common25 as c
        self.fence=Fence()
        self.fence.test(c)
        c.K=c.DL=HOST
        self.dir=HOST/f'hosts/f5-{time.time_ns()}'
        self.bin=binary(tag)
        c.prep(self.dir,self.bin,dict(adapter='frontier5'))
        c.boot(self.dir,mask=0)
        import poextra,popack,native22
        self.lab=c.lab
        self.live=c.lab.live
        self.engine=self.live.nv.LAB
        # Keep the public wire services (including compact C, H/F and replay).
        # Replace the route policy and remove its D selector.
        native22.RouteSession.begin_exchange=exchange
        native22.pick=self.fence.reject
        class D(poextra.Quotes):
            respond=bind(poextra.Quotes.respond,pick=strict)
        poextra.pick=self.fence.reject
        original=inspect.getclosurevars(c.lab.ww.lab.bridge.run).nonlocals
        raw=original['old']
        counter=original['count']
        def wire(job,score,extra,clocks):
            assert job['por_entry']and job['task']=='A' and not job.get('prefix')
            job=dict(job,por=self.cfg)
            j=job.pop('outer_query')
            assert j['tp8_natural']
            job.update(prefix=j['prefix'],**self.offline)
            host=D(self.live,job,self.cfg)
            def evaluate(q):
                i,values=score(q)
                host.planned=i,q['c_menu'],values
                return i,values
            def conditions(q):
                if 'por_keys'in q or 'por_eval'in q:return host.respond(q)
                return extra(q)
            bins=popack.Batches(self.live,self.cfg)
            counter.clear()
            result=raw(job,*bins.wrap(evaluate,conditions,clocks))
            assert host.offer is None
            result[0]['por'].update(cHead=dict(counter),pack=dict(bins.stats),additional=host.records)
            return result
        c.lab.ww.lab.bridge.run=wire
        self.load=tick()-start
    def close(self):self.engine.close()
    def identity(self):
        assert not self.fence.denied
        assert any(Path(r[1])==A/self.bin['path']for r in self.lab.proc_events)
        return dict(host=self.dir.name,load=self.load,pid=os.getpid(),binary=self.bin,processes=self.lab.proc_events,
            control=self.fence.tests,denied=self.fence.denied,loaded=sorted(self.fence.loaded),
            callbacks=dict(route=exchange.__module__,d=strict.__module__,wire=self.lab.ww.lab.bridge.run.__module__),
            modules={k:str(m.__file__)for k,m in sys.modules.items()if str(R)in str(getattr(m,'__file__',''))})
    def fight(self,b,reserve=0,detail=False,offline=None):
        guard()
        self.cfg=PC|dict(reserve=reserve,frontier=detail)
        self.offline=offline or {}
        assert set(self.offline)<={'audit_force','resalt_at','resalt_key'}
        self.lab.pc=self.cfg
        e=self.engine
        self.live.paired.select(self.live.W)
        e.co=('RL',192,self.live.TAG)
        e.extract={};e.arm='L';e.od_inputs=[];e.od_cost=0
        j=self.live.nv.fight_job(b['seed'],b['prefix'],b['expected'])
        del j['prefix']
        j.update(act=b['act'],task='A',outer_query=dict(tp8_natural=True,prefix=b['prefix']),por_entry=True,
                 act2_run=True,act2_chance=True,record=True,extended=True,audit_root_public=True,ov_record=True)
        start=tick()
        w,r=e.run(j,'B2-NBC')
        duration=tick()-start
        assert not r['invalid'] and w['status']in ('Death','BattleVictory','Boss1Clear','Boss2Clear'),w['status']
        assert w['world']==b['seed'] and w['steps']==len(w['tape'])
        assert w['ov_fights'][0]['entry']==b['public']
        assert w['settled'][0]['before']==b['expected']['before']
        assert not self.fence.denied
        return dict(world=w,result=r,wall=duration/1e9,policy_ns=e.policy_ns,lanes=dict(e.calls))
