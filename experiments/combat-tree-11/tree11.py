"""One public-state search. Every accepted decision uses the same G1 and limb(58)."""
from domain11 import *
from contextlib import contextmanager
from functools import lru_cache
from rules11 import CLOSED
import stitch2
from fractions import Fraction
ft=oldmath.ft
w=oldmath.wire8
VERSION='rule3'
@lru_cache(maxsize=1)
def bundle():
    d=OUT/VERSION
    meta=read(d/'pin.json')
    assert meta['parent']==CLOSED and all(digest(d/k)==v for k,v in meta['files'].items())
    assert hardships.env() is w
    stitch2.apply(w)
    return d
@contextmanager
def unit():
    u=w.Unit8.__new__(w.Unit8)
    u.ir=w.setup('prod')
    u.width=387;u.shift=0;u.legacy=False;u.events=[]
    u.p=subprocess.Popen([bundle()/'service.exe'],stdin=-1,stdout=-1)
    try:yield u
    finally:
        if u.p.poll() is None:u.close()
class Tree:
    def __init__(self):
        self.buf=ExitStack()
        self.u=self.buf.enter_context(unit())
        assert get('start.json')['assets']==oldmath.inputs()
        ctx=dict(vars(m),project8=w.project8)
        ctx['restore_auto']=types.FunctionType(m.restore_auto.__code__,ctx)
        self.advance=types.FunctionType(m.advance.__code__,ctx)
        self.p=self.buf.enter_context(closing(oldmath.life8.Life()))
        self.proc=None
    def close(self):
        if self.proc:
            self.proc.stdin.close()
            self.proc.wait()
        self.buf.close()
    def decide(self,g,s,index):
        if self.proc is None or self.proc.poll() is not None:
            self.proc=subprocess.Popen([bundle()/'tree.exe',ft.G1],stdin=-1,stdout=-1,bufsize=1,text=True)
        t=time.perf_counter_ns()
        v=ft.quote2(self.proc,dict(code=g.code,state=g.init),ft.limb(58),0,s)
        d=ft.decode(v)
        assert not d['sampled']
        return dict(d,path=ft.physical.path(d),ns=time.perf_counter_ns()-t,paid=d['fee'],ix=d['j'],
                    report={k:v[k]for k in ('F','L','M','J2','V')if k in v})
    def play(self,request):
        st=time.perf_counter_ns()
        frame,=self.p(**request,init=True,history=True)
        bars,g=opening(frame,self.u)
        record=dict(foe=rules.math5.ids(frame['board']),tags=tags(frame,g),bars=bars,
                    admission_ns=time.perf_counter_ns()-st)
        if bars:return record
        t=time.perf_counter_ns()
        a=dict(codes=[],tape=[],quotes=[],law=[],paid=[],moves=[],turns=[],profile=[0]*3,off=0)
        try:
            self.playout(frame,g,a)
        except (*rules.wide1.EXCEPTIONS,RuntimeError,BrokenPipeError,ZeroDivisionError) as ex:
            record.update(failed=signature(ex),trace=traceback.format_exc()[:1200])
        record.update(math=a,tree_ns=time.perf_counter_ns()-t)
        return record
    def playout(self,f,g,a):
        s=g.init
        planned=[]
        for i in range(220):
            menu=w.compare8(g,s,self.u,f)
            if not planned:
                q=self.decide(g,s,len(a['quotes']))
                a['quotes'].append(q)
                planned=q['path'][:]
                assert planned
            act=planned.pop(0)
            j=menu[act]
            b=f['board']
            a['codes'].append(act);a['tape'].append(j)
            a['moves'].append(f['detail'][j]);a['turns'].append(b['turn'])
            nf,=self.p(actions=[j])
            if 'board'not in nf and g.enemy==202:
                y,bill,num,den=kin_last(self.u,g,s,act,nf)
            else:
                y,bill,num,den=self.advance(g,s,act,self.u,b['hp'],nf,a['profile'])
            assert bill==sum(max(0,v-z)for v,z in nf['paid']) and 0<num<=den
            a['paid'].append(bill);a['law'].append([num,den])
            if y is None:
                assert 'board'not in nf and not planned
                a.update(settled=nf['settled'],death=not nf['settled'])
                return
            assert nf['board']['hp']==(y[123] if g.x[121] else b['hp']-bill)>0
            if planned:assert num==den and nf['board']['turn']==b['turn'] and not nf['board']['choice']
            s,f=y,nf
        raise OverflowError('decision-cap')
def kin_last(u,g,s,act,nf):
    # Followers retreat when the priest falls. Verify all terminal mass, including
    # a compulsory continuation at the end of an autoplay chain.
    cost,_,_,d,rows=u.step(g,s,act)
    assert sum(n for n,_ in rows)==d
    paid=sum(max(0,p-t)for p,t in nf['paid'])
    mass=Fraction()
    for n,y in rows:
        if y[79]==2 and y[5] and y[123] and not y[27]:
            assert u.menu(g,y)==[0]
            c,_,_,e,rest=u.step(g,y,0)
            assert sum(k for k,_ in rest)==e
        else:c,e,rest=0,1,[(1,y)]
        for k,z in rest:
            if z[5] and z[123]:continue
            if cost+c+z[138]-128*int(not z[123])!=paid:continue
            heal=6+12*int('MeatOnTheBone'in g.rel and 2*z[123]<=z[124])
            if nf['settled']==(min(z[124],z[123]+heal)if z[123]else 0):mass+=Fraction(n*k,d*e)
    assert 0<mass<=1
    return None,paid,mass.numerator,mass.denominator
