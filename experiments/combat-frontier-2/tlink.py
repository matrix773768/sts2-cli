"""Feed controlled OP3/OP4 lab observations through TREE-10's immutable public v30 path."""
from lab import *
import orjson, re
from contextlib import closing
os.chdir(R)
sys.path[:]=[d for d in sys.path if Path(d).resolve()!=E]
sys.path.insert(0,str(E.parent/'combat-tree-10'))
import host10 as t
ma=t.math8
def verify():
    manifest=t.OUT/'freeze.json'
    assert t.digest(manifest)=='56055f7644a8a32886d0d5b9e8bbd4e02275de570f98e051787f29df85cb1dfd'
    f=t.read(manifest)
    assert all(t.digest(t.HOME/k)==v for k,v in f['binds']['files'].items())
    assert f['tag']=='confirm1' and f['cfg']['scope']=='original'
    assert t.binary(f['tag'])==f['binds']['exe'] and ma.inputs()==f['binds']['assets']
    return f['cfg']
def opt(i,a,n):
    if i<5:return 3,n*512+8*a+i
    return 4,n*2048+32*a+(0,4,7,19)[i-5]
def labexe(k):
    return t.LOG/f'combat-optimal-{k}/run01/build/v1/lab.exe'
class Live:
    def __init__(self,k):
        self.p=subprocess.Popen([labexe(k),'lab'],stdin=-1,stdout=-1)
    def __call__(self,**kw):
        history=kw.pop('history',False)
        self.p.stdin.write(orjson.dumps(kw)+b'\n');self.p.stdin.flush()
        frames=orjson.loads(self.p.stdout.readline())
        for f in frames:
            if history:f.update(pet=None,history=[],revivals=[])
            if 'board' in f:
                detail=re.findall(r'PlayCard \{[^}]+\}|EndTurn',f.pop('full'))
                assert len(detail)==len(f.pop('menu'))
                f['detail']=detail
        return frames
    def close(self):
        self.p.stdin.close();assert self.p.wait()==0
def demo():
    ready()
    print('assets',verify()['scope'],flush=True)
    with closing(ma.E58()) as h,closing(Live(3))as p3,closing(Live(4))as p4:
        old=h.p
        for i,a in [(0,1),(0,7),(0,10),(6,1),(6,15),(6,22)]:
            k,s=opt(i,a,250301)
            h.p=p3 if k==3 else p4
            req=dict(seed=s)
            f=ma.m.open_live(h.p,dict(req,init=True))
            print(i,a,f.keys(),ma.live_gate(f,h.u),flush=True)
            r=h.quote(req)
            print({k:r[k]for k in ('pass_to_native','error','off','settled','tape','paid','e58_ns')if k in r},flush=True)
            if r.get('quotes'):print(r['quotes'][0]['path'])
        h.p=old
if __name__=='__main__':demo()
