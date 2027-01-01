#![allow(unused_variables,dead_code)]
use std::{collections::{HashMap,BTreeMap},io::{self,BufRead,Write},rc::Rc,time::Instant};
type Map<K,V>=HashMap<K,V,std::hash::BuildHasherDefault<Fold>>;
#[derive(Default)]
struct Fold(u64);
impl std::hash::Hasher for Fold {
    fn finish(&self)->u64{self.0}
    fn write(&mut self,b:&[u8]){for s in b.chunks(8){
        let mut w=[0;8];w[..s.len()].copy_from_slice(s);
        self.0=(self.0.rotate_left(11)^u64::from_le_bytes(w)).wrapping_mul(0x9e3779b97f4a7c15)
    }}
}
include!("stock.rs");
include!("joint.rs");
include!("allocation.rs");
include!("feed.rs");
fn main(){
    for l in io::stdin().lock().lines(){
        let line=l.unwrap();if line.is_empty(){continue}
        run(&line);io::stdout().flush().unwrap()
    }
}
