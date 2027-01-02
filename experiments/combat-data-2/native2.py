"""Physical prefix restoration and observer protocol. No previous controller, no alternative policy."""
from contract2 import *
from sources2 import board
import subprocess
PR=ROOT/'combat-frontier-12.1/build/pr4.exe'
F11=COLD/'lab/label.exe'
class Pipe:
    def __init__(self,exe):
        self.child=subprocess.Popen([str(exe)],stdin=-1,stdout=-1,creationflags=subprocess.CREATE_NO_WINDOW,env=dict(os.environ,RUST_MIN_STACK='16777216'))
    def __call__(self,**q):
        self.child.stdin.write(orjson.dumps(q)+b'\n');self.child.stdin.flush()
        buf=self.child.stdout.readline()
        if not buf:raise RuntimeError(('observer closed',self.child.poll()))
        x=orjson.loads(buf);assert 'error'not in x,str(x)[:280]
        return x
    def close(self):
        self.child.stdin.close();self.child.stdout.close();assert self.child.wait(timeout=15)==0
def boot():
    os.chdir(R);sys.path.insert(0,str(E.with_name('combat-frontier-11')))
    import source11 as src
    for mod in (src.h,src.h.old,src.h.host5,src.h.host6,src.n,src.j,src.play7,src.matches7,src.h.clk):
        mod.H=mod.HOST=H;mod.W=W
    return src
def probe():
    with closing(Pipe(PR)) as pr,closing(Pipe(F11))as other:
        for q in read(W/'demo.gz'):
            z=pr(seed=q['seed'],prefix=q['prefix'],tape=[],trace=True,depth=0)
            v=z['nodes'][0]
            o=other(seed=q['seed'],prefix=q['prefix'],tape=[],solve=False)['last']
            print(q['id'],v['b']['phase'],len(v['m']),sig([q['public'],v['b'],q['before']])==q['opening'],
                v['m']==o['menu'],v['b']==o['board'],q['public']['deck']==o['deck'])
def run(what='probe'):
    if what=='probe':return probe()
    src=boot();print('source',src.h.H,src.j.cfg('Plan'),stamp())
    if what=='proof':
        src.h.setup()
        print('home',src.h.pv.ac.OUT,src.h.pv.h.OUT)
        with closing(src.h.pv.Verify())as v:
            for q in read(W/'demo.gz')[:2]:
                f,=v.probe(seed=q['seed'],prefix=q['prefix'],init=True)
                print(q['id'],f.keys(),f['enc'],sig([q['public'],f['board'],q['before']])==q['opening'])
    if what=='plan':
        demo=read(W/'demo.gz')[:2]
        with closing(src.n.start())as host:
            print('loaded',stamp(),flush=True)
            for q in demo:
                b=board(q);z=host.run(b,src.j.cfg('Plan'))
                print(q['id'],z['wall'],str(z['world']['settled'][0])[:290],host.identity()['denied'])
                publish(W/f"dry/{q['id']}.gz",dict(result=z,mode='Plan',b=b,cfg=host.opts,offline=None))
