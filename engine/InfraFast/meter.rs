#![allow(unsafe_code)] // Read-only Windows thread CPU clock for this profiling build.
use std::{cell::RefCell, time::Instant};
const N:usize=24;
thread_local!{static DATA:RefCell<([[u64;3];N],Vec<(u64,u64)>)>=RefCell::new(([[0;3];N],Vec::new()));}
#[link(name="kernel32")] extern "system"{fn GetCurrentThread()->isize;fn GetThreadTimes(t:isize,c:*mut u64,e:*mut u64,k:*mut u64,u:*mut u64)->i32;}
fn cpu()->u64{let(mut c,mut e,mut k,mut u)=(0,0,0,0);unsafe{assert_ne!(GetThreadTimes(GetCurrentThread(),&mut c,&mut e,&mut k,&mut u),0)};(k+u)*100}
pub struct Meter(usize,Instant,u64);
pub fn enter(id:usize)->Meter{DATA.with(|d|d.borrow_mut().1.push((0,0)));Meter(id,Instant::now(),cpu())}
impl Drop for Meter{fn drop(&mut self){let wall=self.1.elapsed().as_nanos() as u64;let used=cpu()-self.2;DATA.with(|d|{let mut x=d.borrow_mut();let (cw,cc)=x.1.pop().unwrap();x.0[self.0][0]+=1;x.0[self.0][1]+=wall.saturating_sub(cw);x.0[self.0][2]+=used.saturating_sub(cc);if let Some(p)=x.1.last_mut(){p.0+=wall;p.1+=used;}});}}
pub fn measured<T>(id:usize,f:impl FnOnce()->T)->T{let _g=enter(id);f()}
pub fn save(){if let Ok(path)=std::env::var("FAST_METER"){DATA.with(|d|std::fs::write(path,serde_json::to_vec(&d.borrow().0[..]).unwrap()).unwrap());}}
