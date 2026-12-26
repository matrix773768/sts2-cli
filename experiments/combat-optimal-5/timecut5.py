"""A second finite-horizon reader for the 30178 energy + attack pair.
Prune a subtree only after an explicit zero-loss continuation. Suspended
information states never share decisions past a hand or menu revelation."""
from timing5 import *
def build(tag):
    origin=mathbuild.generate
    def generate(n,modules):
        src=origin(n,modules)
        # Same exact rational solver, now memoize public decision states as
        # well as the pre-reveal integrals. Never load this as a victory DP.
        x=src.replace('}else{UNPROVEN}','}else{FREE}').replace('if dt==0{return Err("bad-horizon")}','if dt==0{return Ok(())}')
        assert x!=src
        return x.replace('    witness:HashMap<Key,u8>,','    decisions:HashMap<Key,(Bounds,u8)>,witness:HashMap<Key,u8>,').replace('witness:HashMap::default(),','decisions:HashMap::default(),witness:HashMap::default(),').replace(
            '        let mut actions=[0u8;96];','        let mut actions=[0u8;96];').replace(
            '    fn pick(&mut self,s:State,t:u8,r:u8)->Result5<(Bounds,u8)>{',
            '''    fn pick(&mut self,s:State,t:u8,r:u8)->Result5<(Bounds,u8)>{
        if let Some(&v)=self.decisions.get(&(s,t,r)){return Ok(v)}
        let v=self.raw_pick(s,t,r)?;
        if self.decisions.len()<680000{self.decisions.insert((s,t,r),v);}
        Ok(v)
    }
    fn raw_pick(&mut self,s:State,t:u8,r:u8)->Result5<(Bounds,u8)>{''')
    mathbuild.generate=generate
    mathbuild.build(tag,16)
class Cut(Prefix):
    def __init__(self,m,verify,tag,cap=110000000):
        super().__init__(real(30178),m,verify,cap)
        self.folder=J/f'delayed/{tag}/tiers{int(verify)}'
    def solve(self,s,t):
        if (s,t)in self.memo:return self.memo[s,t]['cost']
        self.stats['prefix']+=1
        dest=self.folder/(identity(t,s)+'.gz')
        g=self.u.host
        if dest.exists():
            q=read(dest);assert q['s']==key(s) and q['t']==t
            z=F(q['value']);self.memo[s,t]=dict(cost=z);return z
        if self.stats['prefix']%300==0:
            safe();print(self.verify,self.stats,(t,s[21]),now(),flush=True)
        assert left()>4000
        skip,act=self.resolve(g,s,t)
        costs={PASS:skip};values={'Skip':skip}
        # If the opponent can already be held to zero, all missing lower
        # bounds are zero too. This is the only pruning of menu actions.
        if skip:
            for name in sorted(catalog(),reverse=self.verify):
                c,x=self.u.cast(s,name)
                values[name],_=self.resolve(c,x,t)
            costs[OFFER]=law(values,self.verify)
        choices={}
        if skip and costs[OFFER]:
            moves=self.m.menu(g,s)
            if self.verify:moves.reverse()
            for a in moves:
                paid,draw,end,d,rows=self.m.step(g,s,a)
                assert end or not draw
                v=F(paid)
                if not end or t>1:
                    refs=[]
                    for w,x in rows:
                        if not done(x):
                            v+=F(w,d)*self.solve(x,t-end)
                            refs.append([identity(t-end,x),w,d])
                    choices[str(a)]=refs
                costs[a]=v
        best=min(costs,key=lambda a:(costs[a],a==PASS,a==OFFER,a))
        rec=dict(t=t,s=key(s),value=str(costs[best]),action=best,ordinary=act,children=choices,
            detail={str(a):str(c)for a,c in costs.items()},offered={k:str(v)for k,v in values.items()})
        store(dest,rec)
        self.memo[s,t]=dict(cost=costs[best]);return costs[best]
def run(tag,ver,verify):
    m=Machine(ver)
    try:
        a=stamp(m);z=Cut(m,bool(verify),tag);s=z.u.start
        ans=z.solve(s,2);b=stamp(m)
        result=read(z.folder/(identity(2,s)+'.gz'))
        report=dict(value=str(ans),stats=z.stats,n=len(list(z.folder.glob('*.gz'))),start=identity(2,s),version=ver,
            wall=b[0]-a[0],cpu=b[1]-a[1],peak=b[2],at=now())
        store(z.folder.with_suffix('.json'),report)
        print(report,result['detail'],now(),flush=True)
    except Exception:
        tb=traceback.format_exc()
        print(tb[-580:],z.stats,now())
        store(z.folder.parent/(z.folder.name+'-failure'+str(time.time_ns())+'.json'),dict(error=tb,stats=z.stats,at=now()))
        raise
    finally:m.close()
if __name__=='__main__':
    if sys.argv[1]=='build':build(sys.argv[2])
    if sys.argv[1]=='run':run(sys.argv[2],sys.argv[3],int(sys.argv[4]))
