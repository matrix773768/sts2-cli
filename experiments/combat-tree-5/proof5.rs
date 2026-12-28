// Derived from SOLVE-8 cert. No mode in which an unexpanded outcome wins.
// Tables belong to exactly one (rule binary, outer game, unbounded payment,
// request, stage). No live ticket, menu ranking or neural context here.
mod proof5 {
use super::*;
pub const Q:u64=5_354_228_880_000; // multiple of lcm(1..24)
pub const INF:u64=u64::MAX;
pub type Node=(State,u8,u8);
pub type Table=HashMap<Node,Band>;
#[derive(Copy,Clone)]
pub struct Band {
    pub lo:u64, pub hi:u64, pub a:u8, pub worst:u32, pub rival:u64,
    pub width:usize, pub chance:bool, pub crosses:bool,
}
const CUT:Band=Band{lo:0,hi:INF,a:255,worst:0,rival:0,width:0,chance:false,crosses:false};
const WIN:Band=Band{hi:0,..CUT};
#[derive(Default)]
pub struct Meter {
    nodes:u64, edges:u64, hits:u64, rows:u64, turn:u64, step:u64, cap:u64,
    omit:u64, pruned:u64, unresolved:u128, binding:u64,
}
pub struct Stage {
    pub memo:Table, pub root:Node, pub m:Meter, pub cap:u64, pub atoms:usize
}
pub fn situation(s:&State)->(usize,u32) {
    let hp=[0,1,2,57,EXTRA_HP].map(|i|s.x[i] as u32);
    (hp.iter().filter(|&&v|v>0).count(),hp.iter().sum())
}
pub fn actions(g:&Game,s:State)->Option<Vec<u8>> {
    let view=generation_view(g,&s).ok()?;
    let mut a=[0;96];let n=legal(view.as_ref().unwrap_or(g),s,&mut a);
    if n==0{return None}
    Some(a[..n].to_vec())
}
pub fn mass(game:&Game,m:Move,limit:usize)->Option<(u64,Mass)> {
    if m.draw==0 && m.state.x[FORK]==0{return Some((1,vec![(m.state,1)]))}
    if generation_mass(&m).is_some_and(|n|n>limit as u64){return None}
    let view=generation_view(game,&m.state).ok()?;
    let g=view.as_ref().unwrap_or(game);
    if DealTickets::new(g,m).is_some_and(|e|e.total()>500000){return None}
    let (d,v)=branches(g,m,false);
    assert!(d>0&&v.iter().all(|e|e.1>0)&&v.iter().map(|e|e.1).sum::<u64>()==d);
    (v.len()<=limit).then_some((d,v))
}
impl Stage {
    pub fn new(s:State,p:(u8,u8,u64,usize))->Self{
        let(a,t,cap,atoms)=p;
        assert!(a<=40&&t<=6&&cap<=240000&&atoms<=8192);
        Self{memo:Table::default(),root:(s,a,t),m:Meter::default(),cap,atoms}
    }
    fn solve(&mut self,g:&Game,key:Node)->Band{
        let(s,b,t)=key;
        if s.won(){return WIN}
        if let Some(q)=self.memo.get(&key){self.m.hits+=1;return *q}
        if s.x[121]!=0 || b==0 {self.m.binding+=1;return CUT}
        if self.m.nodes>=self.cap||self.m.rows>=22*self.cap{self.m.cap+=1;return CUT}
        let Ok(view)=generation_view(g,&s)else{self.m.binding+=1;return CUT};
        let here=view.as_ref().unwrap_or(g);
        let mut a=[0;96];
        let n=legal(here,s,&mut a);
        if n==0{self.m.binding+=1;return CUT}
        self.m.nodes+=1;
        let mut list:Vec<_>=a[..n].iter().map(|&a|(a,play(here,s,a))).collect();
        list.sort_unstable_by_key(|&(a,m)|(!m.state.won(),m.cost,m.turn,m.draw!=0,m.state.x[FORK]!=0,situation(&m.state).1,a));
        let mut z=Band{lo:INF,rival:INF,..CUT};
        for (a,m) in list {
            self.m.edges+=1;
            let pay=m.cost as u64*Q;
            let mut lo=pay;
            let mut hi=INF;
            let mut worst=0;
            let mut width=0;
            let mut chance=false;
            let mut crosses=m.turn;
            if pay>=z.hi {self.m.pruned+=1}
            else if m.state.won(){hi=pay}
            else if m.turn && t==0{self.m.turn+=1}
            else if b<=1{self.m.step+=1}
            else if self.m.rows>=22*self.cap {self.m.cap+=1}
            else if let Some((d,l))=mass(g,m,self.atoms){
                let den=u128::from(d);
                let(mut left,mut right,mut open)=(0u128,0u128,false);
                self.m.rows+=l.len()as u64;
                width=if l.len()>1 && l.iter().any(|v|v.0!=l[0].0){l.len()}else{1};
                chance=width>1;
                let mut missing=d;
                for (u,w) in l{
                    let v=self.solve(g,(u,b-1,t-u8::from(m.turn)));
                    left+=v.lo as u128*w as u128;
                    if v.hi==INF{open=true}
                    else{
                        missing-=w;
                        right+=v.hi as u128*w as u128;
                        worst=worst.max(v.worst);
                        chance|=v.chance;crosses|=v.crosses;
                    }
                    if z.hi<INF && left>=u128::from(z.hi-pay)*den{
                        open=true;self.m.pruned+=1;break
                    }
                }
                // Sum of local missing fractions. Not a root probability.
                self.m.unresolved+=u128::from(missing)*1_000_000_000/den;
                lo+=u64::try_from(left/den).unwrap();
                if !open {assert_eq!(missing,0);hi=pay+u64::try_from(right.div_ceil(den)).unwrap()}
            }else{self.m.omit+=1}
            if hi<z.hi {
                z=Band{lo:z.lo.min(lo),hi,a,worst:worst+m.cost as u32,rival:z.lo,width,chance,crosses};
            }else{z.lo=z.lo.min(lo);z.rival=z.rival.min(lo)}
            if z.hi==0 {z.rival=0;break}
        }
        assert!(z.lo<=z.hi&&z.lo<INF);
        self.memo.insert(key,z);
        z
    }
    pub fn expose(&self,g:&Game,all:bool){
        let mut todo=vec![self.root];
        let mut seen=HashMap::default();
        if all{todo=self.memo.keys().copied().collect()}
        while let Some(k)=todo.pop(){
            let(s,b,t)=k;
            if s.won()||seen.insert(k,()).is_some(){continue}
            let q=self.memo[&k];
            println!("V {b} {t} {} {} {} {} {}",q.a,q.lo,q.hi,q.worst,write_state(s));
            if !all{
                let (m,_)=advance(g,s,&[q.a],true);
                if !m.state.won(){
                    for (v,_)in mass(g,m,self.atoms).unwrap().1{todo.push((v,b-1,t-u8::from(m.turn)))}
                }
            }
        }
    }
}
pub struct Request{
    pub policy:Option<Stage>, pub hi:u64, pub lo:u64, pub nodes:u64,
    pub first:bool, pub selected:usize,
}
impl Request{
    pub fn accepted(&self,gap:u64)->bool{self.hi<INF&&self.hi-self.lo<=gap}
    pub fn run(g:&Game,s:State,levels:usize,gap:u64,serial:usize,dump:u8)->Self{
        let start=Instant::now();
        let mut out=Self{policy:None,hi:INF,lo:0,nodes:0,first:false,selected:0};
        if s.x[121]!=0||s.won()||levels==0{return out}
        for (j,p)in [(12,0,700,88),(14,1,1800,112),(16,2,9000,420),
                      (18,1,24000,640),(20,2,48000,900),(22,3,90000,1200)].into_iter().take(levels).enumerate(){
            let mut dp=Stage::new(s,p);
            let v=dp.solve(g,dp.root);
            let m=&dp.m;
            out.nodes+=m.nodes;
            out.lo=out.lo.max(v.lo);
            out.first|=v.hi<INF&&v.hi<=v.rival;
            let keep=v.hi<out.hi;
            if keep{out.hi=v.hi;out.selected=j+1}
            assert!(out.lo<=out.hi);
            if out.lo==out.hi{out.first=true}
            println!("R {serial} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {}",
               j+1,v.lo,v.hi,v.a,v.rival,v.worst,v.chance as u8,v.crosses as u8,
               m.nodes,m.edges,m.hits,m.rows,m.turn,m.step,m.cap,m.omit,m.pruned,m.unresolved,m.binding,
               out.lo,out.hi,out.first as u8,out.nodes,out.selected,start.elapsed().as_nanos(),p.0,p.1);
            if dump==2{println!("I {}",j+1);dp.expose(g,true)}
            if keep{out.policy=Some(dp)}
            if out.accepted(gap){break}
        }
        if dump==1{if let Some(b)=&out.policy{b.expose(g,false)}}
        out
    }
}
}
