use std::{alloc::{GlobalAlloc,Layout,System},cell::RefCell,sync::atomic::{AtomicU64,Ordering::Relaxed},time::Instant};
static N:AtomicU64=AtomicU64::new(0);
static B:AtomicU64=AtomicU64::new(0);
pub fn allocated(n:usize){N.fetch_add(1,Relaxed);B.fetch_add(n as u64,Relaxed);}
thread_local!{static DATA:RefCell<[[u64;4];19]>=const{RefCell::new([[0;4];19])};}
pub struct Guard(usize,Instant,u64,u64);
impl Guard{pub fn new(k:usize)->Self{Self(k,Instant::now(),N.load(Relaxed),B.load(Relaxed))}}
impl Drop for Guard{fn drop(&mut self){let ns=self.1.elapsed().as_nanos() as u64;DATA.with(|d|{let mut v=d.borrow_mut();let r=&mut v[self.0];r[0]+=1;r[1]+=ns;r[2]+=N.load(Relaxed)-self.2;r[3]+=B.load(Relaxed)-self.3;});}}
pub fn timed<T>(i:usize,f:impl FnOnce()->T)->T{let _t=Guard::new(i);f()}
pub fn take()->[[u64;4];19]{DATA.with(|d|std::mem::take(&mut *d.borrow_mut()))}
