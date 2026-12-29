//! Finite conditional experiments on [0,1). No world, incoming RNG or deck order.
//! A queried coordinate determines a cylinder. Children split its parent only,
//! including non-uniform intent thresholds and zero-cooldown boundary ticks.
use std::cell::RefCell;
const N:u64=1<<53;
#[derive(Clone,Default,Debug)]
pub struct Interval{
 pub lo:f64,pub p:f64,pub choices:usize,pub way:Vec<(u64,u64,u64)>,
 pub borrowed:Vec<String>,pub bridge:u64,pub math:usize,pub due:i32,
 pub draw:bool,pub rank:f64,pub trace:bool,pub reference:bool,
}
thread_local!{static LAW:RefCell<Option<Interval>>=const{RefCell::new(None)};}
thread_local!{pub static DISABLE:std::cell::Cell<bool>=const{std::cell::Cell::new(false)};}
pub fn active()->bool{LAW.with(|l|l.borrow().is_some())}
pub fn begin(rank:f64,trace:bool,reference:bool){
 assert!((0.0..1.0).contains(&rank));
 LAW.with(|l|assert!(l.replace(Some(Interval{rank,p:1.,trace,reference,..Default::default()})).is_none()))
}
pub fn finish()->Interval{LAW.with(|l|l.take().unwrap())}
pub fn math(){LAW.with(|l|if let Some(z)=l.borrow_mut().as_mut(){z.math+=1})}
pub fn borrow<T>(event:impl FnOnce()->String,func:impl FnOnce()->T)->T{
 if DISABLE.with(|v|v.get()){std::panic::resume_unwind(Box::new(event()))}
 let st=std::time::Instant::now();
 let (i,b)=LAW.with(|l|{let mut l=l.borrow_mut();let z=l.as_mut().unwrap();z.borrowed.push(event());(z.borrowed.len(),z.bridge)});
 struct Time(std::time::Instant,u64);
 impl Drop for Time{fn drop(&mut self){LAW.with(|l|{if let Some(z)=l.borrow_mut().as_mut(){z.bridge=self.1+self.0.elapsed().as_nanos()as u64;}})}}
 let _clock=Time(st,b);let _=i;func()
}
pub fn draw(due:i32){LAW.with(|l|if let Some(z)=l.borrow_mut().as_mut(){if z.choices==0{z.due=due;z.draw=true;}})}
fn take(z:&mut Interval,a:u64,b:u64,n:u64){
 assert!(a<b&&b<=n);
 if b-a==n{return} if z.reference{std::panic::resume_unwind(Box::new("unknown9"));}
 if z.trace{z.way.push((a,b,n))}
 let span=(b-a)as f64;
 z.lo+=z.p*(a as f64/n as f64);
 z.p*=span/n as f64;
 z.rank=((z.rank*n as f64-a as f64)/span).clamp(0.,1.-f64::EPSILON);
 z.choices+=1;
}
pub fn uniform(n:u64)->Option<u64>{
 LAW.with(|l|{let mut l=l.borrow_mut();let z=l.as_mut()?;
 if n==1{return Some(0)}
 if z.reference{std::panic::resume_unwind(Box::new("unknown9"))}
 let j=((z.rank*N as f64)as u64).min(N-1);
 let bucket=|q:u64|(q as f64/N as f64*n as f64)as u64;
 let i=bucket(j);
 let a=boundary(0,j,|q|bucket(q)>=i);
 let b=boundary(j+1,N,|q|bucket(q)>i);
 take(z,a,b,N);Some(i)})
}
fn boundary(mut a:u64,mut b:u64,mut yes:impl FnMut(u64)->bool)->u64{
 while a<b{let c=(a+b)/2;if yes(c){b=c}else{a=c+1}}
 a
}
fn threshold(bucket:impl Fn(u64)->usize)->Option<usize>{
 LAW.with(|l|{let mut l=l.borrow_mut();let z=l.as_mut()?;
 let i=((z.rank*N as f64)as u64).min(N-1);let k=bucket(i);
 let a=boundary(0,i,|j|bucket(j)>=k);
 let b=boundary(i+1,N,|j|bucket(j)>k);
 take(z,a,b,N);Some(k)})
}
pub fn branch(w:&[f32],total:f32)->Option<usize>{
 threshold(|v|{
 let mut x=(v as f64/N as f64*total as f64)as f32;
 for(i,&a)in w.iter().enumerate(){x-=a;if x<=0.{return i}}
 w.len()-1})
}
pub fn rarity()->Option<f32>{
 threshold(|v|{let x=(v as f64/N as f64)as f32;if x<=0.1{0}else if x<=0.35{1}else{2}}).map(|k|[0.05,0.2,0.7][k])
}

