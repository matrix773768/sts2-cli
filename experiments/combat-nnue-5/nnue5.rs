mod definitions5;
mod facts5;
mod online5;
include!("nativefacts.rs");
use std::io::{BufRead,Write};
use serde_json::{Value as V,json};
use sts2_core::damage_trace as tr;
use sts2_core::run_manager::RunAction as A;
use spire_engine::{environment::Environment,entity_input::{Driver,Frame},public::Board};
use std::time::Instant;
fn begin(seed:u32)->(Driver,Frame){
    let mut d=Driver::new(seed);let f=d.observe();(d,f)
}
fn locate(f:&Frame,i:usize)->Option<usize>{
    (0..f.view().menu.len()).find(|k|f.native_index(*k)==Some(i))
}
fn view(d:&Driver,f:&Frame)->V{
    let v=f.view();
    json!({"act":v.run.act,"floor":v.run.floor,"hp":v.run.hp,"phase":v.run.phase,"board":v.combat,"enc":d.environment().encounter(),"menu":v.menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>()})
}
include!("driver5.rs");
fn query(q:&V)->V{
    if q["cmd"]=="real"{return real(q).unwrap_or_else(|s|json!({"error":s}))}
    if q["cmd"]=="gather"{return gather(q)}
    if q["cmd"]=="arrive"{return arrive(q)}
    let(mut d,mut f)=begin(q["seed"].as_u64().unwrap()as u32);
    let mut fights=vec![];let mut open=false;
    for (i,raw) in q["actions"].as_array().unwrap().iter().enumerate(){
        let v=f.view();
        if !open && v.combat.is_some(){fights.push((i,v.run.act,d.environment().encounter(),v.combat.unwrap().hp))}
        open=v.combat.is_some();
        let Some(k)=locate(&f,raw.as_u64().unwrap()as usize) else{return json!({"error":i,"now":view(&d,&f),"fights":fights})};
        match d.step(&f,k){Ok(next)=>f=next,Err(x)=>return json!({"out":format!("{x:?}"),"at":i,"fights":fights})}
    }
    json!({"now":view(&d,&f),"fights":fights})
}
fn main(){
    boot();
    if let Some(out)=std::env::args().nth(1){emit_native(&out);return}
    for k in ["CD2_SLOT","OPTIMAL_4","OPT5_CELL"]{assert!(std::env::var_os(k).is_none())}
    std::thread::Builder::new().stack_size(16<<20).spawn(||{
      for line in std::io::stdin().lock().lines(){
        let v:V=serde_json::from_str(&line.unwrap()).unwrap();
        let res=query(&v);
        println!("{}",res);
        std::io::stdout().flush().unwrap();
      }
    }).unwrap().join().unwrap();
}
