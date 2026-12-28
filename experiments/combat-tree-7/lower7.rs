// Evidence for an incumbent commitment and for repeated use of its frozen controller.
// No value in the fixed-policy map can become an all-actions lower bound.
#[derive(Clone,Copy)]
struct Params7{
    pre:u64,post:u64,depth:u8,atoms:usize,style:u8,share:u64,look:u8,calls:u64,
    near:u32,tries:usize,pre_ok:u8,post_ok:u8,target:u8,gate:u8,
}
impl Params7{
    fn read(x:&mut Tokens)->Self{
        let z=Self{pre:num(x),post:num(x),depth:num(x),atoms:num(x),style:num(x),share:num(x),
                   look:num(x),calls:num(x),near:num(x),tries:num(x),pre_ok:num(x),post_ok:num(x),
                   target:num(x),gate:num(x)};
        assert!(z.pre<=240000&&z.post<=240000&&z.depth<=3&&z.atoms<=8192&&z.style<=31&&z.share<=80);
        assert!(z.look<=8&&z.calls<=512&&z.tries<=64&&z.pre_ok<=4&&z.post_ok<=4&&z.target<=4);
        z
    }
}
fn law7(g:&Game,f:Front,cap:usize)->Option<(u64,Mass)>{
    if f.m.state.won(){return Some((1,vec![(f.m.state,1)]))}
    let (d,l)=proof5::mass(g,f.m,cap)?;
    let mut order=Vec::<(State,u64)>::new();
    let mut p=HashMap::<State,usize>::default();
    for (s,w)in l{
        if let Some(&j)=p.get(&s){order[j].1+=w}
        else{p.insert(s,order.len());order.push((s,w))}
    }
    order.sort_by_key(|a|std::cmp::Reverse(a.1));
    Some((d,order))
}
struct Quote7{
    f:Front,d:u64,mass:Mass,raw:u64,last:u64,fixed:u64,known:u64,
}
impl Quote7{
    fn new(g:&Game,f:Front,atoms:usize)->Self{
        let(d,mass)=law7(g,f,atoms).unwrap_or_default();
        let c=bill7(f.spent);
        Self{f,d,mass,raw:c,last:c,fixed:c,known:0}
    }
    fn payment(&self)->u64{bill7(self.f.spent)}
    fn recompute(&mut self,dp:&Engine7){
        let mut early=0u128;let mut later=0u128;let mut n=0;
        if self.d==0{return}
        for &(x,w)in &self.mass{
            let base=dp.lower(x);
            if base>0||x.won(){n+=w}
            early+=u128::from(base)*w as u128;
            later+=u128::from(base.max(*dp.flow.get(&x).unwrap_or(&0)))*w as u128
        }
        self.known=n;self.last=self.last.max(self.payment()+floor7(early,self.d));
        self.fixed=self.fixed.max(self.payment()+floor7(later,self.d));
        assert!(self.fixed>=self.last)
    }
    fn price(&mut self,dp:&mut Engine7,g:&Game,p:Params7,n:u64){
        let save=dp.cap;
        if n>0 && self.d>0{
            dp.cap=n;
            for h in 0..=p.depth.min(1){
                for &(s,_)in &self.mass{
                    if dp.stop(){break}
                    if h>0&&dp.memo.get(&(s,12,0)).is_some_and(|q|q.lo==q.hi){continue}
                    dp.eval(g,(s,12+2*h,h),NO7);
                }
                if dp.stop(){break}
            }
        }
        dp.cap=save;self.recompute(dp);self.raw=self.last
    }
    fn descend(&mut self,dp:&mut Engine7,g:&Game,net:&Net,cfg:Config2,p:Params7,goal:u64){
        if self.d==0||p.look==0||p.calls==0||self.fixed>goal||goal==NO7{return}
        // The actual remaining counter is not used in hypothetical base-policy calls.
        for j in 0..self.mass.len(){
            let (s,_)=self.mass[j];
            if dp.m.alt>=p.calls || self.fixed>goal{break}
            if s.won(){continue}
            dp.shadow(g,s,net,cfg,p,p.look);
            self.recompute(dp);
        }
    }
}
impl Engine7{
    fn shadow(&mut self,g:&Game,s:State,net:&Net,cfg:Config2,p:Params7,remaining:u8){
        if remaining==0||s.won()||s.x[121]!=0||self.forced.contains_key(&s)||self.m.alt>=p.calls{return}
        let tick=Instant::now();
        let mut old=Search2::new(g,s,net,cfg);old.branch2();
        let f=old.commit();
        self.m.alt+=1;self.m.alt_ns+=tick.elapsed().as_nanos();
        self.forced.insert(s,f);
        drop(old);
        let mut sum=Quote7::new(g,f,p.atoms);
        if remaining>1{
            for &(x,_)in &sum.mass{
                if self.m.alt>=p.calls{break}
                self.shadow(g,x,net,cfg,p,remaining-1)
            }
        }
        sum.recompute(self);
        self.flow.insert(s,sum.fixed.max(self.lower(s)));
    }
}
#[derive(Clone,Copy)]
struct Summary7{
    lo:u64,hi:u64,worst:u32,pots:u16,level:u8,b:u8,t:u8,first:u8,closed:u8,
}
impl Summary7{
    fn open()->Self{Self{lo:0,hi:NO7,worst:0,pots:0,level:0,b:0,t:0,first:0,closed:0}}
    fn see(&mut self,q:Value7,b:u8,t:u8){
        self.lo=self.lo.max(q.lo);
        if q.hi<self.hi || (q.hi==self.hi&&q.hi!=NO7&&q.pots<self.pots){
            if self.first==0{self.first=t+1}
            self.hi=q.hi;self.b=b;self.t=t;self.level=t+1;self.worst=q.top;self.pots=q.pots;
        }
        assert!(self.lo<=self.hi);
        if self.lo==self.hi&&self.closed==0{self.closed=t+1}
    }
    fn safe(&self,hp:u32)->bool{self.hi!=NO7&&self.worst<hp}
    fn weak(&self,kind:u8,hp:u32)->bool{
        if !self.safe(hp){return false}
        match kind{
            1=>self.hi==0&&self.pots==0,
            2=>self.hi==self.lo&&self.pots==0,
            3=>self.hi==self.lo,
            4=>self.hi==0,
            _=>false
        }
    }
}
fn limit7(start:u64,depth:u8,h:u8,cap:u64)->u64{
    let x=if h==depth{cap}else if h==0{(cap/7).clamp(50,1200)}
          else if h==1{(cap/3).clamp(240,6500)}else{cap/2};
    (start+x).min(cap)
}
impl Engine7{
    // The incumbent's price is only an exclusive cutoff. At the last
    // level we can fall back to ordinary minimization with untouched keys.
    fn challenge(&mut self,g:&Game,s:State,p:Params7,mut q:Option<&mut Quote7>,hp:u32,
                 step:usize,phase:u8,log:u8,now:Instant)->Summary7{
        let mut z=Summary7::open();
        let mut ceiling=q.as_ref().map_or(0,|v|v.last);
        let cap=self.cap;
        let start=self.work();let save=self.style;
        for h in 0..=p.depth{
            if self.work()>=cap{break}
            let b=12+2*h;
            self.cap=limit7(start,p.depth,h,cap);
            let target=match p.target{
                1=>ceiling.max(1),
                2 if ceiling>0=>ceiling,
                3 if h!=p.depth=>ceiling.max(1),
                4 if h==0=>1,
                _=>NO7
            };
            self.style=if target==NO7{save&3}else{save};
            let t=self.eval(g,(s,b,h),target);
            z.see(t,b,h);
            if let Some(x)=q.as_mut(){
                x.recompute(self);ceiling=x.last;
            }
            if log>=1{
                println!("B7 {step} {phase} {h} {} {} {} {} {} {} {} {target} {} {} {} {}",
                  t.lo,t.hi,z.lo,z.hi,ceiling,z.worst,z.pots,self.m.nodes,self.m.rows,self.m.hits,now.elapsed().as_nanos());
            }
            if z.hi==z.lo || (z.hi<ceiling && z.safe(hp)){break}
        }
        self.cap=cap;self.style=save;z
    }
}
