use spire_engine::{entity_input::Driver,environment::Environment,outer_value};
use std::io::{self,BufRead,Write};
use serde_json::{Value,json};
fn inspect(j:&Value)->Value{
    let mut d=if j["standard"]==true{Driver::from_environment(Environment::standard(j))}
        else{Environment::natural(j)};
    let f=d.observe();let v=f.view();
    json!({"fields":d.environment().cd_fields(),"entry":outer_value::snapshot(&d,&f),"opening":v.combat.unwrap(),
        "legal":v.menu.iter().map(|x|format!("{x:?}")).collect::<Vec<_>>(),"mask":v.masked})
}
fn main(){
    let mut out=io::BufWriter::new(io::stdout().lock());
    for line in io::stdin().lock().lines(){
        let v:Value=serde_json::from_str(&line.unwrap()).unwrap();
        let result=std::panic::catch_unwind(||inspect(&v)).unwrap_or(json!({"failure":"entry_rejected"}));
        serde_json::to_writer(&mut out,&result).unwrap();writeln!(out).unwrap();out.flush().unwrap()
    }
}
