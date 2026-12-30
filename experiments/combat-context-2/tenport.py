"""One isolated native host per deployment, no mutable policy globals shared."""
from hostactive import *
import host10 as live
from contextlib import contextmanager
import build10
def binary(tag):
    return types.FunctionType(build10.binary.__code__,dict(vars(build10),BASE=OUT/'transfer'))(tag)
@contextmanager
def server(tag):
    f=ten.get('freeze.json');pins=f['binds']
    assert all(digest(ten.HOME/k)==v for k,v in pins['files'].items())
    assert live.binary(f['tag'])==pins['exe'] and live.math8.inputs()==pins['assets']
    assert tag in ('confirm1','tr1')
    live.OUT=live.pv.ac.OUT=live.pv.h.OUT=OUT
    if tag=='tr1':live.binary=binary
    st=time.perf_counter_ns()
    with closing(live.Host(tag))as host:
        dt=time.perf_counter_ns()-st
        def play(r,mode):
            guard()
            root=live.pv.from_p2(host.probe,'dev',(r['i'],r['j']))
            assert req(r)==live.hdr(root['prefix'])
            cfg=f['cfg']
            if tag=='tr1':
                extra=8 if mode==8 else 0
                cfg=dict(cfg,look=dict(cfg['look'],ctx2=0 if extra else mode,samples=cfg['look']['samples']+extra))
            else:assert mode==0
            value=host.play(root,cfg)
            return dict(result=value,status='complete',ns=value['whole'],init=dt)
        yield play
def send(d):
    sys.stdout.buffer.write(b'CX2@'+orjson.dumps(d)+b'\n');sys.stdout.flush()
def service(tag):
    with server(tag)as run:
        send(dict(ready=tag))
        for line in sys.stdin.buffer:
            q=orjson.loads(line)
            send(run(q[0],q[1]))
class Connection:
    def __init__(self,tag):
        self.tag=tag
        self.proc=subprocess.Popen([sys.executable,'-B','-u','-X','utf8',__file__,tag],stdin=-1,stdout=-1)
        assert self.read()['ready']==tag
    def read(self):
        while True:
            line=self.proc.stdout.readline()
            if not line:raise RuntimeError((self.tag,self.proc.wait()))
            if line.startswith(b'CX2@'):return orjson.loads(line[4:])
            info('host',line[-180:])
    def run(self,r,mode):
        self.proc.stdin.write(orjson.dumps([r,mode])+b'\n');self.proc.stdin.flush()
        return self.read()
    def close(self):
        self.proc.stdin.close()
        assert self.proc.wait()==0
if __name__=='__main__':service(sys.argv[1])
