use serde::Deserialize;
use serde_json::{json,Value};
use spire_engine::{
    capacity::{input::Input,model::Net},cross_zone::graph::Rules,
    entity_input::{atom_text,Assets,Driver,Encoder,Frame},
    entity_network::prepare::{prepare,Features},
};
use std::{io::{self,BufRead},path::Path};
#[allow(dead_code)]
mod evaluator {
    include!("mixed.rs");
    pub fn redirect(v:View,a:RunAction)->Option<RunAction>{correct(v,a)}
}
#[derive(Deserialize)]
struct Job {seed:u32,prefix:Vec<usize>,tape:Vec<usize>,inputs:bool}
fn step(d:&mut Driver,f:&Frame,id:usize)->Frame {
    let local=(0..f.view().menu.len()).position(|i|f.native_index(i)==Some(id)).unwrap();
    d.step(f,local).expect("audit replay")
}
fn audit(j:Job,a:&Assets,feat:&Features,net:&Net)->Value {
    let mut d=Driver::new(j.seed);let mut f=d.observe();
    for id in j.prefix{f=step(&mut d,&f,id);}
    let mut remaps=vec![];
    for (t,id) in j.tape.iter().enumerate(){
        let v=f.view();
        let legal:Vec<_>=(0..v.menu.len()).filter_map(|i|f.native_index(i)).collect();
        for (i,&native) in legal.iter().enumerate(){
            if let Some(target)=evaluator::redirect(v,v.menu[native]){
                let to=legal.iter().position(|&k|v.menu[k]==target).unwrap();
                remaps.push([t,i,to]);
            }
        }
        f=step(&mut d,&f,*id);
    }
    if !j.inputs{return json!({"map":remaps});}
    let mut enc=Encoder::default();let e=enc.encode(f.view(),a);let p=prepare(e,a,feat);
    let x=Input::build(&p,&net.forms,true);
    let entities:Vec<_>=e.entities.iter().enumerate().map(|(i,node)|{
        let s=node.value_offset as usize;
        json!([i,node.kind,node.zone,node.position,node.parent,atom_text(node.identity,a,&e.text),
              &e.values[s..s+node.value_count as usize],x.id[i],x.num[i].as_slice()])
    }).collect();
    json!({"entities":entities,"roles":p.actions})
}
fn main(){
    let a=Assets::load();let f=Features::frozen(&a);let args:Vec<_>=std::env::args().collect();
    let net=Net::load(Path::new(&args[1]),&f,&Rules::load());
    for line in io::stdin().lock().lines(){
        println!("{}",audit(serde_json::from_str(&line.unwrap()).unwrap(),&a,&f,&net));
    }
}
