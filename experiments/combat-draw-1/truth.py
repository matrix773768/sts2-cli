from lab import *
from fractions import Fraction as F
sys.path.insert(0,str(OP))
import cache4,dp
from build9 import once
Z4=dp.Z
targets=[(61,0,58,0,8),(61,0,59,0,8),(0,0,70,0,8),(0,1,70,0,8),(0,3,70,0,9),(0,4,70,0,10),(7,0,44,45,14)]
def code():
    # Keep the existing optimized cache for a double target. A single target
    # also benefits from identical-generation storage. "61" is local to DRAW.
    s=cache4.cached('c8')
    s=once(s,'assert!(matches!(g.i,7|19));','assert!(matches!(g.i,7|19|61|0));')
    s=once(s,'match g.i{','''match g.i{
        61=>{if m==1{g.s+=7}else{loss=6+s}},''')
    s=once(s,'type Menu=Rc<Vec<Out>>;',(HOME/'index.rs').read_text())
    s=once(s,'struct Solver{','struct Solver{mode:u8,')
    s=once(s,'Self{a,slabs:', 'Self{mode,a,slabs:')
    s=once(s,'fast:mode==1','fast:mode!=2')
    s=once(s,'let n=&mut self.stats[0];let a=self.a;', 'let n=&mut self.stats[0];let a=self.a;let mode=self.mode;')
    s=once(s,'Rc::new(r)','Rc::new(Index::new(r,mode))')
    s=once(s,'for &o in self.menu(g,e,d).iter(){','for &o in self.menu(g,e,d).filtered(h){')
    s=once(s,'if (0..10).any(|k|o.need[k]>h[k]){continue}','')
    # The slab key omits the horizon. For single-target experiments run the original exact depth key.
    return s
def scalar():
    s=(OP/'kernel.rs').read_text()
    return once(s,'match g.i{','''match g.i{
        61=>{if m==1{g.s+=7}else{loss=6+s}},''')
def ordinary():
    s=code()
    kernel=scalar()
    v=s[s.index('    fn menu('):s.index('fn main()')]
    kernel=kernel[:kernel.index('    fn menu(')]+v+kernel[kernel.index('fn main()'):]
    for a,b in [('type Menu=Rc<Vec<Out>>;',(HOME/'index.rs').read_text()),('struct Solver{','struct Solver{mode:u8,'),('Self{a,pre:', 'Self{mode,a,pre:'),('fast:mode==1','fast:mode!=2')]:kernel=once(kernel,a,b)
    return kernel
def compiled(tag):
    d=OUT/'truth';d.mkdir(exist_ok=True)
    files={'standard':scalar,'fast':ordinary,'clock':code,'duo':lambda:cache4.cached('c8')}
    src=d/(tag+'.rs');exe=d/(tag+'.exe')
    buf=files[tag]().encode()
    if not src.exists():write(src,buf)
    assert src.read_bytes()==buf
    if not exe.exists():rustc(src,exe,'-A','warnings','-C','overflow-checks=on')
    return exe
def session(tag):
    o=dp.DP.__new__(dp.DP)
    o.p=subprocess.Popen([compiled(tag)],stdin=-1,stdout=-1)
    return o
def cases(i,x,y):
    if i==61:return (i,x,0,0,0,0,0,0,0,0,0)
    if i==0:return dp.roots(0)[0]
    return next(g for g in dp.roots(i)if g[1:3]==(x,y))
def hands(a):
    import itertools
    b=dp.deck(a)
    for h in itertools.product(*(range(k+1)for k in b)):
        if sum(h)==5:yield h,math.prod(math.comb(n,j)for n,j in zip(b,h))
def expected(i,a,x,y):
    if i==61:
        p=ROOT/'docs/combat-optimal-1/ROOTS.csv'
        r,=[v for v in table(p)if v['root']==f'0.{x}.0']
        assert r['L']==r['U']
        return F(r['L'])
    p=ROOT/'docs/combat-optimal-4/ROOTS.csv'
    r,=[v for v in table(p)if int(v['a'])==a and v['root']==dp.rid(cases(i,x,y))]
    assert r['lower']==r['upper']
    return F(r['lower'])
def query(o,mode,a,t,g):
    start=o.call(mode,a,t,g)
    details=[];p=0;tot=F(0)
    for h,n in hands(a):
        q=o.call(0,a,t,g,dp.sub(dp.deck(a),h),h,full=True)
        options=[[' '.join(move),*z]for move,z in q[6].items()]
        assert min(F(z[2])for z in options)==F(q[0])
        tot+=F(q[0])*n;p+=n
        details.append(dict(hand=dp.hand(h),n=n,lower=q[0],upper=q[1],actions=options))
    assert tot/p==F(start[0])
    return dict(root=start[:3],den=p,hands=details)
def run():
    verify();rows=[];bench=[];first=[]
    for i,a,x,y,t in targets:
        g=cases(i,x,y);truth=expected(i,a,x,y)
        ctrl='duo'if i==7 else 'standard';new='clock'if i==7 else 'fast'
        title=f'{i}-{a}-{x}-{y}'
        fn=f'truth/{title}.gz'
        if (OUT/fn).exists():
            z=get(fn);bench+=z['bench'];first+=z['first'];rows.append(z['row']);continue
        snap=[];data={};acts=[]
        with closing(session(ctrl))as base,closing(session(new))as other:
            for level in [1,2,t]:
                gold=query(base,1,a,level,g)
                for mode in (3,5):
                    z=query(other,mode,a,level,g)
                    assert z==gold,(title,level,mode)
                data[level]=gold
                if level==t:assert F(gold['root'][0])==F(gold['root'][1])==truth
            for rep in range(5 if i!=7 else 3):
                for mode in ([1,3,5]if rep%2==0 else [5,3,1]):
                    r=(base if mode==1 else other).call(mode,a,t,g)
                    assert F(r[0])==F(r[1])==truth
                    snap.append(dict(case=title,rep=rep,method=mode,ns=r[5][-1],visited=r[5][2],menus=r[5][-2],hits=r[5][1]))
        for a1,a2,deep in zip(*(data[j]['hands']for j in (1,2,t)),strict=True):
            assert a1['hand']==a2['hand']==deep['hand']
            assert deep['lower']==deep['upper']
            def choice(slot):return min(slot['actions'],key=lambda a:(F(a[2]),a[0]))[0]
            q={m:(lo,hi)for m,c,lo,hi in deep['actions']}
            aa,bb=choice(a1),choice(a2)
            def gap(m,z):
                val=q[m][z];return str(F(val)-F(deep['lower'])) if val!='inf'else 'inf'
            acts.append(dict(case=title,hand=deep['hand'],n=deep['n'],den=data[t]['den'],value=deep['lower'],
               one=aa,two=bb,optimal=next(m for m,(l,u) in q.items()if u==deep['lower']),
               lo1=gap(aa,0),hi1=gap(aa,1),lo2=gap(bb,0),hi2=gap(bb,1)))
        med={f'm{m}':round(median(v['ns']for v in snap if v['method']==m)/1e6,5)for m in (1,3,5)}
        row=dict(case=title,i=i,a=a,t=t,truth=str(truth),hands=len(acts),q=sum(len(h['actions']) for h in data[t]['hands']),
           flip=sum(r['one']!=r['two']for r in acts),**med)
        info(row);save(fn,orjson.dumps(dict(data=data,bench=snap,first=acts,row=row),option=orjson.OPT_NON_STR_KEYS))
        bench+=snap;first+=acts;rows.append(row)
    export('TRUTH.csv',rows);export('TRUTH_FIRST.csv',first);export('TRUTH_TIMES.csv',bench)
if __name__=='__main__':run()
