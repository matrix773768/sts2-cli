//! NNUE-5 a51. Finite actual payment plus probability of death. Call only at
//! the boundary of a committed action fragment, before any unknown outcome.
use super::*;
include!("nativefacts.rs");
include!("memory5.inc");
static NET:std::sync::OnceLock<online5::Reader5>=std::sync::OnceLock::new();
pub fn init(){NET.get_or_init(||online5::Reader5::open(&std::env::var("TREE9_MODEL").unwrap()));}
pub fn price(s:&State,kind:&str,source:&str,target:i32,due:i32)->(f64,f64){
 let b=board(s);
 assert!(b.terminal.is_none());
 let obs=native_facts(&json!(b),&memory(s,due),kind,source,target);
 let (paid,risk)=NET.get().unwrap().predict(&obs,true,false);
 assert!(paid.is_finite()&&risk.is_finite());
 (paid as f64,risk as f64)
}
