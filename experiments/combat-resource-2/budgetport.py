"""Frozen host. Evaluation ticket crosses only the physical environment boundary."""
from budgetenv import *
from hostactive import api,hp,pn,req,closing,ExitStack,lanes
import host10 as live
import buildbudget,inspect,textwrap
from tenport import Connection as Original
def setup():
    api.pv.ac.OUT=api.pv.h.OUT=hp.live.OUT=pn.old.OUT=live.OUT=OUT
    api.p.guard=guard
    pn.old.time=pn.Stems()
setup()
def hostfn():
    s=textwrap.dedent(inspect.getsource(live.Host.native))
    for a,b in [
        ("w,r=self.lab.run", "if self.physical is not None:q.update(resalt_at=self.physical[0],resalt_key=self.physical[1])\n    w,r=self.lab.run"),
        ("path=entry['options'][k][0]","path=entry.get('resource',{}).get('committed',entry['options'][k][0])")]:
        assert s.count(a)==1;s=s.replace(a,b)
    d=dict(vars(live));exec(s,d);return d['native']
import ctypes
processes=[]
def clock():
    total=time.process_time_ns()
    for p in processes:
        if p.poll() is not None:continue
        fields=[ctypes.c_ulonglong() for _ in range(4)]
        assert ctypes.windll.kernel32.GetProcessTimes(ctypes.c_void_p(int(p._handle)),*[ctypes.byref(k)for k in fields])
        total+=100*(fields[2].value+fields[3].value)
    return total
def instrument():
    original=subprocess.Popen.__init__
    def new(self,*args,**kwargs):
        original(self,*args,**kwargs)
        processes.append(self)
    subprocess.Popen.__init__=new
def playfn():
    s=textwrap.dedent(inspect.getsource(live.Host.play))
    s=s.replace("start=time.perf_counter_ns()","ts=clock();start=time.perf_counter_ns()")
    s=s.replace("self.independent(r,x)","x['cpu']=clock()-ts;self.independent(r,x)")
    d=dict(vars(live),clock=clock);exec(s,d);return d['play']
class Host(live.Host):
    play=playfn()
    physical=None
    native=hostfn()
def base(r,probe):
    root=api.pv.from_p2(probe,'dev',(r['i'],r['j']))
    assert req(r)==live.hdr(root['prefix'])
    return root
class Paired:
    """TREE-3 depth1, independent paired_world observer. G3 ignores ticket."""
    def __init__(self):
        base=LOG/'combat-tree-3/run01/native/depth1'
        assert digest(base/'host.exe')==read(base/'meta.json')['sha']
        weights=os.pathsep.join(str(LOG/f'combat-nnue-5/run01/weights/a{i}/model.bin')for i in [51,173])
        self.p=subprocess.Popen([base/'host.exe','lab'],stdin=-1,stdout=-1,env=dict(os.environ,MODELS_N5=weights,RUST_MIN_STACK='16777216'))
    def __call__(self,**q):
        self.p.stdin.write(orjson.dumps(q)+b'\n');self.p.stdin.flush()
        return orjson.loads(self.p.stdout.readline())
    def close(self):
        self.p.stdin.close();assert self.p.wait()==0
def frames(r,ticket,tape,probe,at=0):
    if at:
        head=probe(**req(r),actions=tape[:at],init=True)
        tail=probe(ticket=ticket,actions=tape[at:],init=True)
        assert head[-1]["board"]==tail[0]["board"] and head[-1]["detail"]==tail[0]["detail"]
        z=head+tail[1:]
    else:z=probe(**req(r),ticket=ticket,actions=tape,init=True)
    assert len(z)==len(tape)+1 and [a['index']for a in z[1:]]==tape
    return z
def evidence(seq,tape):
    m=[p['detail'][j]for p,j in zip(seq[:-1],tape,strict=True)]
    fees=[sum(max(0,x-y)for x,y in p['paid'])for p in seq[1:]]
    return dict(moves=m,paid=sum(fees),fees=fees,drink=sum(x.startswith('DrinkPotion')for x in m))
def run(host,root,r,options,original):
    guard()
    cfg=ten.get('freeze.json')['cfg']
    if not original:
        look=cfg['look']
        cfg=dict(cfg,look=dict(look,samples=look['samples']+options.get('extra',0)))
        if options.get('rule'):cfg['look']['resource']=options['rule']
    else:assert not options.get('extra')and not options.get('rule')
    ticket=options.get('ticket')
    if ticket is None:
        y=host.play(root,cfg)
    else:
        assert r['cell']not in ('1Weak','1Normal')
        host.physical=(options.get('at',0),ticket)
        st=time.perf_counter_ns()
        try:y=host.native(root['prefix'],dict(host.cfg,**cfg))
        finally:host.physical=None
        y.update(whole=time.perf_counter_ns()-st)
        seq=frames(r,ticket,y['tape'],host.paired,options.get('at',0))
        assert seq[0]['board']['hp']==root['prefix']['entry']
        assert seq[-1]['settled']==y['settled']and y['won']==(y['settled']>0)
        y.update(evidence(seq,y['tape']))
        y.update(public=sha(orjson.dumps(seq[0])),last=sha(orjson.dumps(seq[-1])))
    return dict(result=y,status='complete',ns=y['whole'])
def send(d):
    sys.stdout.buffer.write(b'CX2@'+orjson.dumps(d)+b'\n');sys.stdout.flush()
def service(tag):
    instrument()
    orig=tag=='confirm1'
    pins=ten.get('freeze.json')['binds']
    assert live.binary('confirm1')==pins['exe'] and live.math8.inputs()==pins['assets']
    if not orig:live.binary=buildbudget.binary
    last=None
    with closing((live.Host if orig else Host)(tag))as h,closing(Paired())as paired:
        h.paired=paired
        send(dict(ready=tag))
        for line in sys.stdin.buffer:
            r,options=orjson.loads(line)
            if last!=r:root=base(r,h.probe);last=r
            send(run(h,root,r,options,orig))
class Connection(Original):
    def __init__(self,tag):
        self.tag=tag
        self.proc=subprocess.Popen([sys.executable,'-B','-u','-X','utf8',__file__,tag],stdin=-1,stdout=-1)
        assert self.read()['ready']==tag
if __name__=='__main__':service(sys.argv[1])
