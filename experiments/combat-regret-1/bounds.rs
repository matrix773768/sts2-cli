// State = full public mathematical state. A memo improvement is valid at
// every horizon. The limits affect effort only, never the meaning of a bound.
const INF:u64=NO7;
const UNIT:u64=U7;
#[derive(Clone,Copy)]
struct Proof{lo:u64,hi:u64,a:u8,prev:usize}
const UNKNOWN:Proof=Proof{lo:0,hi:INF,a:255,prev:0};
const WIN:Proof=Proof{hi:0,..UNKNOWN};
#[derive(Default,Clone,Copy)]
struct Cell{last:usize,mark:u32}
#[derive(Default)]
struct Meter{nodes:u64,hits:u64,edges:u64,rows:u64,overflow:u64,draws:u64,ignored:u64,blocked:u64}
struct Lab{
    map:HashMap<State,Cell>,log:Vec<Proof>,m:Meter,
    stop:u64,epoch:u32,width:usize,unique:usize,
}
fn public_law(g:&Game,m:Move,width:usize,physical:bool)->Option<(u64,Mass)>{
    if m.state.won() || (m.draw==0&&m.state.x[FORK]==0){return Some((1,vec![(m.state,1)]))}
    if generation_mass(&m).is_some_and(|n|n>width as u64){return None}
    let view=generation_view(g,&m.state).ok()?;
    let here=view.as_ref().unwrap_or(g);
    if DealTickets::new(here,m).is_some_and(|z|z.total()>500000){return None}
    let (d,arr)=branches(here,m,physical);
    assert!(d>0&&!arr.is_empty()&&arr.iter().all(|(_,w)|*w>0)&&arr.iter().map(|(_,w)|*w).sum::<u64>()==d);
    Some((d,arr))
}
impl Lab{
    fn lookup(&self,s:State)->Proof{
        if s.won(){return WIN}
        self.map.get(&s).map(|v|self.log[v.last]).unwrap_or(UNKNOWN)
    }
    fn used(&self)->u64{
        self.m.nodes.max(self.m.rows.div_ceil(24)).max(self.m.overflow.div_ceil(4))
    }
    fn full(&self)->bool{self.used()>=self.stop || self.map.len()>=self.unique}
    fn expand(&mut self,g:&Game,s:State,b:u8,t:u8)->Proof{
        if s.won(){return WIN}
        if b==0||self.full(){return self.lookup(s)}
        if s.x[121]!=0{self.m.blocked+=1;return UNKNOWN}
        let old=self.map.entry(s).or_default();
        let q=self.log[old.last];
        if old.mark==self.epoch||q.lo==q.hi{self.m.hits+=1;return q}
        old.mark=self.epoch;
        self.m.nodes+=1;
        let Ok(view)=generation_view(g,&s)else{self.m.blocked+=1;return q};
        let here=view.as_ref().unwrap_or(g);
        let mut acts=[0;96];let n=legal(here,s,&mut acts);
        if n==0{self.m.blocked+=1;return q}
        let mut order=Vec::with_capacity(n);
        for &a in &acts[..n]{
            let m=play(here,s,a);
            let rank=(!m.state.won(),m.cost,a!=q.a,doses7(a)>0,m.turn,
                m.draw!=0||m.state.x[FORK]!=0,proof5::situation(&m.state).1,a);
            order.push((rank,a,m))
        }
        order.sort_unstable_by_key(|x|x.0);
        let(mut floor,mut ceiling,mut action)=(INF,q.hi,q.a);
        for (_,a,m)in order{
            self.m.edges+=1;
            let c=m.cost as u64*UNIT;let mut lo=c;let mut hi=INF;
            if c>=ceiling{self.m.ignored+=1}
            else if m.state.won(){hi=c}
            else if b>1&&(!m.turn||t>0)&&!self.full(){
                let level=t-u8::from(m.turn);
                if m.draw==0&&m.state.x[FORK]==0{
                    self.m.rows+=1;
                    let k=self.expand(g,m.state,b-1,level);
                    lo+=k.lo;
                    if k.hi!=INF{hi=c+k.hi}
                }else{
                    self.m.draws+=1;
                    if let Some((d,mut arr))=public_law(g,m,self.width,false){
                        if arr.len()>self.width{self.m.overflow+=arr.len()as u64}
                        else{
                            self.m.rows+=arr.len()as u64;
                            arr.sort_unstable_by_key(|v|std::cmp::Reverse(v.1));
                            let(mut l,mut u,mut done)=(0u128,0u128,0u64);
                            for (y,w)in arr{
                                let z=self.expand(g,y,b-1,level);
                                l+=u128::from(z.lo)*w as u128;
                                if z.hi!=INF{u+=u128::from(z.hi)*w as u128;done+=w}
                                if ceiling<INF&&l>=u128::from(ceiling-c)*d as u128{break}
                            }
                            lo+=floor7(l,d);
                            if done==d{hi=c+ceil7(u,d)}
                        }
                    }else{self.m.blocked+=1}
                }
            }
            floor=floor.min(lo);
            if hi<ceiling{ceiling=hi;action=a}
            if ceiling==0{floor=0;break}
        }
        let lo=q.lo.max(floor);
        assert!(lo<=ceiling&&lo<INF);
        if lo==q.lo&&ceiling==q.hi{return q}
        let prev=self.map[&s].last;
        let v=Proof{lo,hi:ceiling,a:action,prev};
        self.map.get_mut(&s).unwrap().last=self.log.len();
        self.log.push(v);v
    }
    fn deepen(&mut self,g:&Game,s:State,b:u8,t:u8,stop:u64){
        self.stop=stop;self.epoch+=1;
        self.expand(g,s,b,t);
    }
}
