from cm2 import *
class Unit(math5.Machine):
    def __init__(self,tag):
        self.d=Z2/'build'/tag;self.meta=read(self.d/'meta.json')
        self.legacy=False;self.width=163;exe=self.d/'math.exe'
        assert hashfile(exe)==self.meta['binary']
        self.p=subprocess.Popen([exe],cwd=self.d,stdin=-1,stdout=-1)
    def last(self):
        return list(map(int,self.exchange('stats')))
    def exchange(self,line):
        self.p.stdin.write((line+'\n').encode());self.p.stdin.flush()
        v=self.p.stdout.readline().decode();assert v
        return v.split()
class Solver:
    def __init__(self,tag,large=None):
        self.small=Unit(tag)
        self.large=Unit(large)if large else None
        self.p=self.small.p;self.last_width=8
    def solve(self,*a,**kw):
        self.last_width=8
        q=self.small.solve(*a,**kw)
        if q.get('stop')=='width'and self.large:
            self.last_width=32
            return dict(self.large.solve(*a,**kw),retry_width=True)
        return q
    def menu(self,*a):return self.small.menu(*a)
    def step(self,*a):return self.small.step(*a)
    def last(self):return (self.large if self.last_width==32 else self.small).last()
    def close(self):
        self.small.close()
        if self.large:self.large.close()
def clock2(u,lab=None):
    return [time.perf_counter_ns(),meter()[0],meter(u.p)[0],
        meter(u.large.p)[0]if getattr(u,'large',None)else 0,meter(lab.p)[0]if lab else 0]
def cost2(a,b):
    return dict(before=a,after=b,wall=b[0]-a[0],cpu=sum(b[1:4])-sum(a[1:4]),physical=b[4]-a[4])
def quote(u,f,t=2,limit=1400000,cap=90000):
    # Start at the public frame. Include all allocation/teardown, encoding, width retry and physical binding.
    a=clock2(u)
    g=Game(f);q=u.solve(g,g.init,t,mode=3,limit=limit,cap=cap)
    if 'act'in q:q['idx']=check.menu(g,f)[q['act']]
    b=clock2(u)
    return dict(answer=q,peak=max(meter(u.p)[1],meter(u.large.p)[1]if getattr(u,'large',None)else 0),**cost2(a,b))
def signature(q):return tuple(q.get(k)for k in ('lo','up','act','den','stop'))
def public_digest(f,t,limit,cap):
    g=Game(f)
    return sha(raw(dict(version='V0_113_0+pending',game=g.code,state=list(map(str,g.init)),units=list(map(str,g.units(t,g.init))),
        menu=check.menu(g,f),t=t,limit=limit,cap=cap,mode=3,selection='strict-improve-first',frame=sha(raw({k:f[k]for k in ('deck','board','enc','detail')})))))
