"""Build a new isolated actor on the immutable FR1 combat and evaluation plumbing."""
from lab import *
import importlib.util
def old():
    spec=importlib.util.spec_from_file_location('legacy_build',OLD/'build.py')
    b=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)
    b.W=W
    b.adapters()
def patch(src,needle,rep):
    assert src.count(needle)==1,needle
    return src.replace(needle,rep)
def core():
    x=(OLD/'front.rs').read_text('utf8')
    def sub(needle,rep):
        nonlocal x
        x=patch(x,needle,rep)
    sub('b[8] -= f / 3;', 'b[8] -= f / 3;\n    b[9] -= f % 3;')
    sub('8 => (1, 0, 0, 14),','8 => (1, 0, 0, 14),\n        9 => (2,0,30,15),')
    sub('g.f += 3\n    }','g.f += 3\n    } else if k==9 {g.f+=1}')
    sub('for k in [0, 1, 2, 4, 5, 6, 7, 8]','for k in [0, 1, 2, 4, 5, 6, 7, 8, 9]')
    # Historical forecasts assume at most one copy per power. Only use them on supported decks.
    sub('if g.f > 0 {\n                    h[8] = 0\n                }','if g.f >= 3 { h[8] = 0 }\n                if g.f%3>0 {h[9]=0}')
    sub('struct Actor {','struct Actor {\n    planner: Option<Plan>,')
    sub('r: Rules::new(a),\n            f: Forecast::new(a),','planner:Plan::new(a,name,end),\n            r: Rules::new(a),\n            f: Forecast::new(a),')
    sub('let mut h = self.f.horizon(m, s.b, y.post, self.end, target);','''if let Some(p)=&mut self.planner {
            z.q=y.pay as f64+p.price(y.post,s.b,k);
            return z
        }
        let mut h = self.f.horizon(m, s.b, y.post, self.end, target);''')
    sub('let mut v = 1e5;','let mut v = 1e5;')
    sub('fn main() {','fn legacy() {')
    return x
def build(tag='fr2'):
    ready()
    assert tag.isidentifier()
    old()
    (W/'engine.rs').write_text(core(),'utf8')
    rust=TOOL/'rustc.exe'
    env=dict(os.environ,FRONT_BUILD=str(W.resolve()),PATH=str(TOOL)+os.pathsep+os.environ['PATH'])
    flags=['--edition=2021','-O','-C','overflow-checks=on','-C','linker='+str(next(TOOL.parent.rglob('*gcc.exe')))]
    exe=W/(tag+'.exe')
    subprocess.run([rust,*flags,E/'run.rs','-o',exe],check=True,env=env)
    print(tag,digest(exe),flush=True)
if __name__=='__main__':build(*sys.argv[1:])
