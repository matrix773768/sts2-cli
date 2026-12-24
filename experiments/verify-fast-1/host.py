"""Real POR-3 and DATA-1 entry adapters. Policy and audit selection have no shared RNG."""
from common import *
import polab as lab,poentry,spec,work,gc
from multiprocessing.util import Finalize
from functools import wraps
FIX='fixed'
NAT='natural'
VERSION='r1'
OLD='FROZEN'
MODES=[OLD,'FULL','TRAIN','DEV','ONLINE']
def prepare(folder,lane):
    assert not folder.exists() and lane in (FIX,NAT)
    b=read(U/'build.json')
    b['binary']=lab.engine('a2' if lane==FIX else 'frozen')
    assert b['binary']['sha256']==('7d05b7793fb8408d6ae72a62575d90858d9c1a4573ab5b65c36f45ff9e0f51d9' if lane==FIX else '0ad357d7da6bd165de01c4add7b7576a680a9b7ac5a981cfcd0c5ab11785f05a')
    put(folder/'build.json',b)
    put(folder/'start.json',dict(at=now(),lane=lane,scope='VERIFY-FAST engineering'))
    return b['binary']
def order(lane,dev,n,start=0):
    if lane==FIX:
        tag='Droot' if dev else 'Dfight'
        rows=[]
        for i in range(start,start+n):
            ix=read(work.pathix(Q/'runs'/tag,i,'source'))
            assert ix['arm']=='source' and ix['i']==i
            rows.append(dict(seed=ix['seed'],lane=lane,tag=tag,i=i,digest=ix['digest'],battles=ix['fights']))
        return rows
    assert lane==NAT
    # DATA-1 emitted training identities only, never validation or final.
    ps=sorted((U/'training').glob('*-L.gz'),key=lambda p:hashlib.sha256(('VF1|'+p.name).encode()).digest())
    return [dict(lane=lane,seed=int(p.stem[:-2]),source=fh(p)) for p in ps[(0 if dev else 64)+start:(0 if dev else 64)+start+n]]
def donor(task):
    if task['lane']==NAT:
        return None
    p=Q/'runs'/task['tag']
    a=spec.unpack(work.pathof(p,task['i'],'source'),task['digest'])['data'][0]
    assert a['seed']==task['seed'] and a['verification']=='FULL' and a['verified']
    assert len(a['world']['settled'])==task['battles'],task
    return a
def tick():
    global cost
    cost=Counter()
class Pipe:
    def __init__(self,role):
        self.role=role
        self.p=subprocess.Popen([exe,role],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW)
    def close(self):
        self.p.stdin.close()
        self.p.stdout.close()
        assert self.p.wait(15)==0
    def call(self,jobs):
        r=self.role
        if r=='boundary':jobs=[dict(seed=j['seed'],tape=j['act2_replay']) for j in jobs]
        t=clock();data=orjson.dumps(jobs)+b'\n';u=clock()
        self.p.stdin.write(data);self.p.stdin.flush()
        line=self.p.stdout.readline();v=clock()
        assert line,(r,self.p.poll())
        meta,buf=line.split(b'\t',1)
        counts=orjson.loads(meta);rows=orjson.loads(buf)
        assert len(rows)==len(jobs)==counts['requests']
        cost.update({r+'.'+k:x for k,x in counts.items()})
        cost.update({r+'.bytes':len(data)+len(line),r+'.encode':u-t,r+'.decode':clock()-v,r+'.pipe':v-u})
        return rows
def proof(role,jobs):
    if not jobs:return []
    if role not in pipes:
        pipes[role]=Pipe(role)
        Finalize(None,pipes[role].close,exitpriority=34)
    return pipes[role].call(jobs)
class MeterPath(type(Path())):
    """Measure completed I/O around the frozen verifier, without changing its payload."""
    def write_bytes(self,b):
        t=clock()
        n=super().write_bytes(b)
        cost['file_write']+=clock()-t;cost['wire_out']+=n
        return n
    def read_bytes(self):
        t=clock()
        b=super().read_bytes()
        cost['file_read']+=clock()-t;cost['wire_in']+=len(b)
        return b
class MeterRead:
    def __init__(self,stream):self.stream=stream
    def __getattr__(self,k):return getattr(self.stream,k)
    def readline(self,*args):
        t=clock()
        z=self.stream.readline(*args)
        cost['old_wait']+=clock()-t
        return z
def intercept(role,original):
    def run(jobs):
        if not jobs:return []
        assert mode in (OLD,'FULL'),('unexpected full',role,mode)
        s=clock()
        k=role
        if role=='paired':k='quotes' if jobs[0].get('chance_first_c') else 'settle'
        rows=original(jobs) if mode==OLD else proof(role,jobs)
        if mode==OLD:
            proc=original.__self__.proc
            if not isinstance(proc.stdout,MeterRead):proc.stdout=MeterRead(proc.stdout)
        cost[k+'_sec']+=clock()-s
        cost[k+'_jobs']+=len(jobs)
        if capture is not None:capture.append((role,jobs,rows))
        return rows
    return run
def timed(fn,key):
    @wraps(fn)
    def run(*args,**kw):
        s=clock()
        result=fn(*args,**kw)
        cost[key]+=clock()-s
        return result
    return run
def boot(folder,slots=None):
    global lane,exe,engine,mode,capture,pipes,reader
    gc.disable();tick()
    lane=read(folder/'start.json')['lane']
    meta=read(T/'build'/VERSION/'meta.json')
    assert meta['manifest']['src/bin/vfproof.rs']==fh(H/'vfproof.rs')
    exe=base.resolve(meta['binary'],A)
    lab.Q=HOME;lab.put=put;lab.safe=lab.check=guard
    lab.boot(folder,slots,p=6)
    engine=lab.ww.lab;mode=None;capture=None;pipes={}
    assert fh(Path(engine.proof.exe))=='84b2c9ae08b801ce53ab47269bd4284204fd800fc86917c2800cb60be1b6ee2d',engine.proof.exe
    for role,worker in (('paired',engine.proof),('act',engine.act_proof),('boundary',engine.boundary_proof),('outer',engine.outer_proof)):
        worker.work=MeterPath(worker.work)
        worker.check=intercept(role,worker.check)
    assert engine.audit.proof is engine.proof
    engine.run=timed(engine.run,'play')
    if lane==NAT:
        import read_world as reader
        reader.U=folder
        reader.start()
        tr=lab.live.paired.TRACE
        tr.run=timed(tr.run,'retrace')
    global bind3,review
    import importlib.util
    def original(name):
        spec0=importlib.util.spec_from_file_location('vf_'+name,base.HERE/(name+'.py'))
        mod=importlib.util.module_from_spec(spec0)
        spec0.loader.exec_module(mod)
        return mod
    sys.path.insert(0,str(base.HERE))
    bind3=original('bind3')
    bind3.sig=base.sig;bind3.Counter=Counter
    review=original('review')
    import act2_proof
    act2_proof.conditional_proof=timed(act2_proof.conditional_proof,'BC')
    import poextra
    poextra.certify=timed(poextra.certify,'D')
def fixed(b,cfg):
    # Same host callbacks, POR config, native prefix and budget as poentry.battle.
    import poidentity
    live=lab.live
    lab.pc=cfg
    live.paired.select(live.W)
    engine.co=poidentity.hard(cfg,live.TAG)
    engine.extract={};engine.arm='L';engine.od_inputs=[];engine.od_cost=0
    j=live.nv.fight_job(b['seed'],b['prefix'],b['expected'])|dict(act=b['act'])
    q=dict(j,task='A',outer_query=dict(tp8_natural=True,prefix=b['prefix']),por_entry=True,act2_run=True,
           act2_chance=True,record=True,extended=True,audit_root_public=True,ov_record=True)
    del q['prefix']
    w,r=engine.run(q,'B2-NBC')
    poidentity.check(w,cfg)
    return dict(seed=b['seed'],world=w,result=r,offset=len(b['prefix']),lanes=dict(engine.calls),
                status=w['status'],verification='pending',verified=False)
def natural(seed):
    import act2_play
    live=lab.live;ww=lab.ww
    lab.pc={};ww.arm='L';ww.forced=None;ww.planner.begin()
    live.paired.select(live.W)
    engine.co=('ALL',96,live.TAG);engine.extract={};engine.arm=ww.engine.ARM
    engine.od_inputs=[];engine.od_cost=0;engine.reset_counts(True)
    w,r=engine.produce(seed,live.nv.LEGACY,chance=True,profile=False)
    return dict(seed=seed,world=w,result=r,inputs=engine.od_inputs,model_requests=list(engine.bridge.requests),
                network=engine.ids[live.W],lanes=dict(engine.calls),status=act2_play.status_of(w),verified=False,verification='pending')
def generate(seed,b,level):
    global mode
    mode=level
    old=level in (OLD,'FULL')
    if b:
        cfg=spec.config('P')
        return poentry.battle(b,cfg) if old else fixed(b,cfg)
    return lab.full(seed,{}) if old else natural(seed)
def request(a,b):
    j=dict(seed=a['seed'],tape=a['world']['tape'],prefix=[])
    if b:j.update({k:b[k] for k in ('act','floor','room','enc','boss','prefix')})
    return j
