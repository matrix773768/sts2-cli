// Full-legal search for a witness. A goal is an exclusive cost cut, never
// a lower bound. An interrupted AND node cannot yield a finite upper.
type Key7=(State,u8,u8);
const U7:u64=proof5::Q;
const NO7:u64=proof5::INF;
fn bill7(c:u32)->u64{c as u64*U7}
fn ceil7(a:u128,d:u64)->u64{u64::try_from(a.div_ceil(d as u128)).unwrap()}
fn floor7(a:u128,d:u64)->u64{u64::try_from(a/(d as u128)).unwrap()}
fn consumed7(a:u8)->u16{matches!(a,82|84..=87|92|94..=97|118|119)as u16}
// A "resource-free" witness may neither drink nor discard a potion.
fn doses7(a:u8)->u16{consumed7(a)+matches!(a,83|91)as u16}
#[derive(Clone,Copy,Debug)]
struct Value7{lo:u64,hi:u64,a:u8,top:u32,pots:u16}
const CLOSED7:Value7=Value7{lo:0,hi:0,a:255,top:0,pots:0};
const OPEN7:Value7=Value7{hi:NO7,..CLOSED7};
#[derive(Default)]
struct Bill7{
    nodes:u64,edges:u64,rows:u64,hits:u64,omitted:u64,spilled:u64,blocked:u64,
    turn:u64,atoms:u64,cap:u64,bind:u64,pruned:u64,target:u64,early:u64,draws:u64,
    alt:u64,alt_ns:u128,menu:u64,
}
struct Engine7{
    memo:HashMap<Key7,Value7>,m:Bill7,cap:u64,atoms:usize,style:u8,ratio:u64,
    // Forced policy actions are kept out of the optimal-value table.
    forced:HashMap<State,Front>,flow:HashMap<State,u64>,
}
impl Engine7{
    fn new(cap:u64,atoms:usize,style:u8)->Self{
        Self{memo:HashMap::default(),m:Bill7::default(),cap,atoms,style,ratio:22,
            forced:HashMap::default(),flow:HashMap::default()}
    }
    fn work(&self)->u64{self.m.nodes.max(self.m.rows.div_ceil(self.ratio))}
    fn stop(&self)->bool{self.work()>=self.cap}
    fn branches(&mut self,g:&Game,m:Move)->Option<(u64,Mass)>{
        if m.draw==0&&m.state.x[FORK]==0{return Some((1,vec![(m.state,1)]))}
        if self.m.spilled>=self.cap*2||self.m.rows>=self.cap*self.ratio{
            self.m.blocked+=1;return None
        }
        self.m.draws+=1;
        if generation_mass(&m).is_some_and(|v|v>self.atoms as u64){self.m.omitted+=1;return None}
        let view=generation_view(g,&m.state).ok()?;
        let here=view.as_ref().unwrap_or(g);
        if DealTickets::new(here,m).is_some_and(|d|d.total()>500000){self.m.omitted+=1;return None}
        let(d,mut raw)=branches(here,m,false);
        if raw.len()>self.atoms{self.m.omitted+=1;self.m.spilled+=raw.len()as u64;return None}
        assert!(d>0&&raw.iter().all(|v|v.1>0)&&raw.iter().map(|v|v.1).sum::<u64>()==d);
        // Multiplicity is retained even in early cutoff and failure paths.
        if self.style&1!=0&&raw.len()>1{raw.sort_by_key(|e|std::cmp::Reverse(e.1))}
        Some((d,raw))
    }
    fn eval(&mut self,g:&Game,key:Key7,goal:u64)->Value7{
        let(s,b,t)=key;
        if s.won(){return CLOSED7}
        if let Some(&z)=self.memo.get(&key){self.m.hits+=1;return z}
        if s.x[121]!=0||b==0{self.m.bind+=1;return OPEN7}
        if self.stop(){self.m.cap+=1;return OPEN7}
        let Ok(view)=generation_view(g,&s)else{self.m.bind+=1;return OPEN7};
        let here=view.as_ref().unwrap_or(g);
        let mut choices=[0;96];let n=legal(here,s,&mut choices);
        if n==0{self.m.bind+=1;return OPEN7}
        self.m.nodes+=1;
        let mut xs:Vec<_>=choices[..n].iter().map(|&a|(a,play(here,s,a))).collect();
        let prefer=self.style&2!=0;
        xs.sort_unstable_by_key(|&(a,m)|(!m.state.won(),m.cost,prefer&&doses7(a)>0,m.turn,
                 m.draw!=0||m.state.x[FORK]!=0,proof5::situation(&m.state).1,a));
        let mut best=Value7{lo:NO7,..OPEN7};
        for (i,(a,m)) in xs.into_iter().enumerate(){
            self.m.edges+=1;
            // For a zero-only resource-preserving witness leave the
            // lower endpoint at zero when an item action is skipped.
            if self.style&16!=0&&doses7(a)>0{best.lo=0;continue}
            let cost=bill7(m.cost as u32);
            let ceiling=best.hi.min(goal);
            let mut e=Value7{lo:cost,a,..OPEN7};
            if cost>=ceiling{self.m.pruned+=1}
            else if m.state.won(){e.hi=cost;e.top=m.cost as u32;e.pots=doses7(a)}
            else if m.turn&&t==0{self.m.turn+=1}
            else if b<=1{self.m.atoms+=1}
            else if self.stop(){self.m.cap+=1}
            else if let Some((d,law))=self.branches(g,m){
                let(mut l,mut h,mut max,mut drinks,mut unresolved)=(0u128,0u128,0u32,0u16,d);
                self.m.rows+=law.len()as u64;
                for (y,w)in law{
                    let mut ask=NO7;
                    if self.style&4!=0&&goal!=NO7{
                        let limit=u128::from(ceiling-cost)*d as u128;
                        if h>=limit{self.m.target+=1;break}
                        ask=(limit-h).div_ceil(w as u128).min(NO7 as u128)as u64
                    }
                    let child=self.eval(g,(y,b-1,t-u8::from(m.turn)),ask);
                    l+=child.lo as u128*w as u128;
                    if child.hi!=NO7{
                        h+=child.hi as u128*w as u128;
                        max=max.max(child.top);drinks=drinks.max(child.pots);unresolved-=w
                    }else if self.style&8!=0&&goal!=NO7{self.m.early+=1;break}
                    if ceiling!=NO7&&l>=u128::from(ceiling-cost)*d as u128{self.m.pruned+=1;break}
                }
                e.lo+=floor7(l,d);
                if unresolved==0{
                    e.hi=cost+ceil7(h,d);
                    e.top=max+m.cost as u32;e.pots=drinks+doses7(a)
                }
            }
            let lo=best.lo.min(e.lo);
            if e.hi<best.hi{best=e}
            best.lo=lo;
            if best.hi==0{break}
            if goal!=NO7&&best.hi<goal{
                // Remaining actions were never priced. Positivity alone survives.
                if i+1<n{best.lo=0}
                self.m.target+=1;break
            }
        }
        assert!(best.lo<=best.hi&&best.lo<NO7);
        self.memo.insert(key,best);
        best
    }
    fn lower(&self,s:State)->u64{
        if s.won(){return 0}
        (0..=3).filter_map(|t|self.memo.get(&(s,12+2*t,t)).map(|v|v.lo)).max().unwrap_or(0)
    }
    fn reveal(&self,g:&Game,root:Option<Key7>,all:bool){
        let mut todo=if all{self.memo.keys().copied().collect::<Vec<_>>()}else{root.into_iter().collect()};
        let mut seen=HashMap::default();
        while let Some(key) = todo.pop(){
            let(s,b,t)=key;
            if s.won()||seen.insert(key,()).is_some(){continue}
            let w=self.memo[&key];
            println!("V {b} {t} {} {} {} {} {} {}",w.a,w.lo,w.hi,w.top,w.pots,write_state(s));
            if !all{
                assert!(w.hi<NO7);
                let(m,_)=advance(g,s,&[w.a],true);
                if !m.state.won(){
                    for (u,_)in proof5::mass(g,m,self.atoms).unwrap().1{todo.push((u,b-1,t-u8::from(m.turn)))}
                }
            }
        }
        for (s,f)in &self.forced{
            println!("Y {} {} {} {} {}",self.flow.get(s).copied().unwrap_or(0),f.path,f.len,f.spent,write_state(*s))
        }
    }
    fn met(&self,step:usize,phase:u8,elapsed:u128){
        let m=&self.m;
        println!("M7 {step} {phase} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {elapsed}",
            m.nodes,m.edges,m.rows,m.hits,m.omitted,m.spilled,m.blocked,m.turn,m.atoms,m.cap,m.bind,
            m.pruned,m.target,m.early,m.draws,m.alt,m.alt_ns,m.menu)
    }
}
fn band7(g:&Game,x:&mut Tokens){
    let s=read_state(x);
    let mut d=Engine7::new(num(x),num(x),num(x));
    let b:u8=num(x);let t:u8=num(x);let goal:u64=num(x);let level:u8=num(x);
    assert!(b<=32&&t<=4&&goal>0&&level<=2&&d.cap<=240000&&d.atoms<=8192);
    let start=Instant::now();
    let z=d.eval(g,(s,b,t),goal);
    d.met(0,0,start.elapsed().as_nanos());
    println!("O7 {} {} {} {} {}",z.lo,z.hi,z.a,z.top,z.pots);
    if level>0{d.reveal(g,Some((s,b,t)).filter(|_|z.hi!=NO7),level==2)}
}
