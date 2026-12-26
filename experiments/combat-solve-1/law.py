"""Rebuild conditional costs from a compact action stream.
No strategy calls in the second pass. Exact rational accumulation of
independent physical multiplicities, including halted mass.
"""
from ctxs import *
from frozen import locked,CFG,inputs,msg,decode
from oracle5m import deals,moves
from functools import lru_cache
def tracing():
    s=(Zs/'build/curve/code.rs').read_text()
    s=s.replace('under:bool,','under:bool,trace:Vec<u32>,')
    s=s.replace('if v>=INF{return Truth','self.trace.push(x.p);if v>=INF{return Truth')
    s=s.replace('let ns=start.elapsed().as_nanos();','z.trace.push(x.p);let ns=start.elapsed().as_nanos();')
    s=s.replace('let check=tick.elapsed().as_nanos();','''let check=tick.elapsed().as_nanos();
        for w in &z.trace{print!("{} ",w)}
        println!();io::stdout().flush().unwrap();continue;''')
    gens('audit',s)
def value(r,words):
    # Same public buffer order, but separate rules and probability engine.
    it=iter(words);opened=Counter();hist=Counter()
    @lru_cache(None)
    def draw(b):
        opts=deals(r['mask'],b)
        den=sum(opts.values())
        return [(h,left,F(count,den))for (h,left),count in sorted(opts.items())]
    @lru_cache(None)
    def before(t,g,b):
        if t==0:
            opened['exhausted']+=1
            return F(0),F(1)
        cost=mass=F(0)
        for h,left,p in draw(b):
            c,m=act(t,g,h,left,3,0)
            cost+=c*p;mass+=m*p
        return cost,mass
    def act(t,g,h,b,e,d):
        sequence=decode(next(it))
        hist[t]+=1
        if not sequence:
            opened[str((t,g,h,b,e,d))]+=1
            return F(0),F(1)
        cost=F(0)
        for i,code in enumerate(sequence):
            k=live3.WORDS[code];last=i==len(sequence)-1
            if k=='E':
                assert last
                hit,(y,)=rules4.end(g,d)
                v,w=before(t-1,y,b)
                return cost+hit+v,w
            assert k in moves(g,h,e)
            if k=='L':h=dp.change(h,8,-1);e+=2;cost+=3
            else:g,h,e,d,_=rules4.step(4,g,h,e,d,k)
            if not any(g[1:3]):
                assert last
                return cost,F(0)
            if k=='R':
                assert last and sum(b)>0
                u=F(0)
                for j,n in enumerate(b):
                    if n:
                        v,w=act(t,g,dp.change(h,j,1),dp.change(b,j,-1),e,d)
                        fraction=F(n,sum(b))
                        cost+=fraction*v;u+=fraction*w
                return cost,u
        raise ValueError('uncommitted action')
    cost,open_p=act(16,*roots3.state(r['st']))
    assert next(it,None)is None
    info=dict(paid=str(cost),unfinished=str(open_p),halted=sum(opened.values()),first=next(iter(opened),''),before=before.cache_info().currsize,
              actions=sum(hist.values()))
    before.cache_clear();draw.cache_clear()
    return info
def main():
    locked();tracing()
    u=Engines('audit');rows=inputs()
    cases=[('N02','T1'),('955071','J'),('P00','T1'),('976065','T1'),('P08','J'),('U01','J')]
    for p in sorted((Zs/'curve').glob('*.gz')):
        y=read(p)
        if y['check']['unresolved']:cases.append((y['name'],y['arm']))
    results=[]
    try:
        for n,k in cases:
            path=f'law/{n}-{k}.gz';r=rows[n];q=read(Zs/f'curve/{n}-{k}.gz')['check']
            if not (Zs/path).exists():
                gate();tic=time.monotonic()
                data=u.ask(msg(r['st'],r['mask'],CFG[k]))
                info=value(r,map(int,data.split()));info.update(id=n,arm=k,seconds=time.monotonic()-tic,stream=sha(data))
                assert abs(float(F(info['paid']))-q['policy'])<1e-8
                assert abs(float(F(info['unfinished']))-q['unresolved'])<1e-20
                # The root counter also includes current-turn hypothetical R continuations.
                assert info['actions']<=q['replan']+1
                print(n,k,info['actions'],info['halted'],info['first'],flush=True)
                puts(path,info)
            results.append(read(Zs/path))
    finally:u.close()
    table(Ds/'LAW.csv',results)
if __name__=='__main__':main()
