use serde::Deserialize;
use spire_engine::{capacity::model::Net, cross_zone::graph::{Graph,Rules}, entity_input::Assets, entity_network::prepare::{Packed,Features}};
use std::{fs,io::{BufRead,BufReader,BufWriter,Write},path::Path};
#[derive(Deserialize)]
struct Frame {
    ids:Vec<u16>, weights:Vec<f32>, ends:Vec<u32>, groups:Vec<u8>, static_rows:Vec<u16>,
    links:Vec<[u32;2]>, focus:Vec<u32>, actions:Vec<[i32;3]>, kinds:Vec<u16>, send:Vec<[u32;3]>, recv:Vec<[u32;2]>
}
fn main() {
    let a:Vec<_>=std::env::args().collect();
    let f=Features::frozen(&Assets::load());
    let net=Net::load(Path::new(&a[1]),&f,&Rules::load());
    let mut out=BufWriter::new(fs::File::create(&a[3]).unwrap());
    for (i,line) in BufReader::new(fs::File::open(&a[2]).unwrap()).lines().enumerate() {
        let r:Frame=serde_json::from_str(&line.unwrap()).unwrap();
        let p=Packed{ids:r.ids,weights:r.weights,ends:r.ends,groups:r.groups,static_rows:r.static_rows,links:r.links,focus:r.focus,actions:r.actions};
        let g=Graph{kinds:r.kinds,send:r.send,recv:r.recv};
        if i.to_string()==a[4] {std::env::set_var("REP_TRACE",&a[5]);} else {std::env::remove_var("REP_TRACE");}
        let v=net.forward(&p,&g);
        writeln!(out,"{}",serde_json::json!({"logits":v.logits,"prob":v.prob,"values":v.values})).unwrap();
    }
}
