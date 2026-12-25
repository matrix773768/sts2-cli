"""Separate physical-hand Bellman reader with full first-action branches."""
from global4 import *
def btag(a,t):
    return next('b'+str(n)for n in (8,12,16,24)if (1441440*scale(a))**t*100000<2**(64*n))
def high(s):return math.inf if s=='inf'else F(s)
def interval(y):
    return F(y[0]),high(y[1])
def groups(m):
    by=defaultdict(list)
    for path,(_,l,u)in m.items():by[path[0]].append((F(l),high(u)))
    return {k:[str(min(t))for t in zip(*v)]for k,v in by.items()}
class Both:
    def __init__(self,a,t):
        self.a=a;self.t=t;self.new=True
        self.p=subprocess.Popen([K/'build'/btag(a,t)/'dp.exe'],stdin=-1,stdout=-1)
    def go(self,g,b,h=None,e=3,d=0,t=None):
        p=self.p
        x=[int(self.new),self.a,t or self.t,*g,*b]
        if h is not None:x.extend([*h,e,d])
        self.new=False
        p.stdin.write((' '.join(map(str,x))+'\n').encode());p.stdin.flush()
        y=p.stdout.readline().split()
        assert y and y[-9]==b'=',(x,y)
        den=int(y[-6],16)
        opt={y[j].decode():[fn(w,den)for w in y[j+1:j+3]]for j in range(0,len(y)-9,3)}
        if h is not None:assert set(opt)==set(legal(self.a,g,h,e))
        return [fn(w,den)for w in y[-8:-6]],opt,list(map(int,y[-5:]))
    def close(self):
        self.p.stdin.close();assert self.p.wait()==0
def dual(i,a,y):
    f=K/f"review/{cell(i,a)}/d{y['t']:02}.json"
    if f.exists():return
    z=Both(a,y['t']);st=tick(z.p);seen={}
    for g in roots(i):
        w,m,stats=z.go(g,deck(a))
        assert w==y['v'][rid(g)][:2],(i,a,y['t'],g,w,y['v'][rid(g)])
        seen[rid(g)]=w
    res=elapsed(st,z.p);z.close()
    put(f,dict(v=seen,stats=stats,t=y['t'],parent=sha(raw(y)),**res))
    print(cell(i,a),y['t'],stats[-1],round(res['wall']/1e9,2),round(res['peak']/1e6),now(),flush=True)
def process(i,a):
    if not (curve(i,a)/'stop.json').exists():return
    r=loadpath(i,a)
    dual(i,a,r[-1])
def check_modes():
    for i in order:
        for a in (0,1,4,7,10,22):
            t=3 if i in (7,19)else 7
            z=DP();b=Both(a,t);g=roots(i)[0];x=deck(a)
            l,u,*_=z.call(1,a,t,g)
            assert b.go(g,x)[0]==[l,u]
            for h,r,w in draws(a,0,x)[0]:
                lo,hi,_,_,_,_,menu,_=z.call(0,a,t,g,r,h,3,0,True)
                v,opts,_=b.go(g,r,h)
                assert v==[lo,hi]and groups(menu)==opts
            z.close();b.close()
        print('modes',i,now(),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='test':check_modes()
    else:
        for i in map(int,sys.argv[1:]):
            for j,a in cases():
                if i==j:process(i,a)
