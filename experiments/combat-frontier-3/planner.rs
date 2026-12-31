use serde_json::{json,Value};
use spire_engine::{entity_input::{Driver,Frame},environment::Outcome,public::{Board,CardFact}};
use sts2_core::run_manager::RunAction::*;
use std::{io::{self,BufRead,Write},time::Instant};
fn advance(d:&mut Driver,f:&Frame,a:usize)->Frame {
    let j=a-usize::from(f.view().masked.is_some_and(|m|m<a));
    assert_eq!(f.native_index(j),Some(a));d.step(f,j).unwrap()
}
fn fresh(d:&Driver,key:u64)->(Driver,Frame){
    let mut a=Driver::from_environment(d.environment().paired_world(key));
    let b=a.observe();(a,b)
}
fn visible(f:&Frame)->Value{
    let v=f.view();
    json!([v.combat,v.menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>(),v.masked])
}
fn run(q:&Value)->Value{
    let t=Instant::now();
    let mut d=Driver::new(q["seed"].as_u64().unwrap()as u32);
    let mut f=d.observe();
    for i in q["prefix"].as_array().unwrap(){f=advance(&mut d,&f,i.as_u64().unwrap()as usize)}
    let b=f.view().combat.unwrap();
    let mut checks=0;
    for k in 1..=3{
       let (v,g)=fresh(&d,k);
       assert_eq!(visible(&g),visible(&f));
       let (_,h)=fresh(&v,42);let (_,z)=fresh(&d,42);
       assert_eq!(visible(&h),visible(&z));checks+=1;
    }
    json!({"board":b,"visible":visible(&f),"checks":checks,"ms":t.elapsed().as_secs_f64()*1000.,"enc":d.environment().encounter()})
}
fn main(){
    for row in io::stdin().lock().lines(){
        let input:Value=serde_json::from_str(&row.unwrap()).unwrap();
        let result=std::panic::catch_unwind(||run(&input)).unwrap_or_else(|_|json!({"error":"failed"}));
        println!("{}",result);io::stdout().flush().unwrap();
    }
}
