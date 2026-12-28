"""Native driver separating the physical ticket and the planner's blind fork."""
from menu3 import *
from roster3 import coords,ticket
import orjson
class Host:
    def __init__(self,tag):
        h=OUT/'native'/tag
        assert digest(h/'host.exe')==get(h/'meta.json')['sha']
        self.p=subprocess.Popen([h/'host.exe','lab'],stdin=-1,stdout=-1,env=dict(os.environ,MODELS_N5=weights(),RUST_MIN_STACK='16777216'))
    def __call__(self,**q):return orjson.loads(post(self.p,orjson.dumps(q)))
    def close(self):
        if self.p.poll()is None:self.p.stdin.close()
        assert self.p.wait()==0
    def start(self,r,key=0,entry=None):
        import roll8
        f=roll8.open_live(self,dict(entry or coords(r),ticket=key))
        assert f['enc'][:2]==[r['enc'],r['room']]
        g=roll8.Game8(f)
        assert list(g.init)==r['state'] and list(g.code)==r['code']
        assert not g.x[121] and f['board']['hp']>0
        return f,g
class C:
    def __init__(self):
        exe=ROOT.parent/'rep3e-build/venv/Scripts/python.exe'
        self.p=subprocess.Popen([exe,'-B','-X','utf8',KIT/'bridge3.py','--repo',ROOT,'--serve'],stdin=-1,stdout=-1)
        self.calls=0; self.send([])
    def send(self,rows):
        self.calls+=1
        a=orjson.loads(post(self.p,orjson.dumps(dict(id=self.calls,rows=rows))))
        assert a['id']==self.calls and len(a['leaves'])==len(rows)
        return a
    def close(self):
        if self.p.poll()is None:self.p.stdin.close()
        assert self.p.wait()==0
@contextmanager
def batch(tag='n1',math='m1',teacher=True):
    pins();t=base()
    import roll8
    with t.worker8('end8')as u,serve(math)as p:
        h=Host(tag);c=C()if teacher else None
        try:yield h,u,p,c
        finally:
            h.close()
            if c:c.close()
def smoke(tag):
    a=get('tune.gz')['rows']
    with batch(tag)as (h,u,p,c):
        import roll8
        for i,r in enumerate(a[:6]):
            f,g=h.start(r);s=g.init
            x=h(fork='begin',audit=True)
            assert x['board']==f['board']and x['deck']==f['deck']
            ops=roll8.compare8(g,s,u,f)
            menu=book(p,g,s,True)
            y=vine(p,g,s,'E')
            assert [unpackword(z[2],z[3])for z in y['F'][:len(menu)]]==[z['path']for z in menu]
            k=ops[0];q=h(fork=0,i=k,script=[],audit=True)
            print(i,len(menu),y['path'],q.keys(),q.get('law',[])[:1])
            actual,=h(actions=[k],observe=True)
            if 'marker'in q:
                assert q['board']==actual['cut'] and q['mem']==actual['mem']
                row=dict(act=1,room=r['room'],marker=-12,deck=f['deck'],board=q['board'])
                price=c.send([row])
                print(price,q['m'])
                save(f'smoke/{tag}/{i}.gz',dict(row=row,price=price,q=q,actual=actual,menu=menu,y=y))
if __name__=='__main__':smoke(sys.argv[1])
