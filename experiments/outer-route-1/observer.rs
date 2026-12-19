//! Read-only native CD1 action-tape observer. No action search or counterfactuals.
use serde_json::{Value,json};
use spire_engine::{entity_input::{Driver,View},environment::Outcome,outer_value};
use std::io::{self,BufRead,Write};
use sts2_core::run_manager::RunAction;
fn resources(v:View)->Value{
    let r=v.run;
    json!([v.combat.map_or(r.hp,|b|b.hp),r.max_hp,r.gold,r.potions.len(),r.relics.len(),
        r.deck.iter().filter(|c|c.level>0).count(),r.deck.len()])
}
fn read(j:&Value)->Value{
    let mut d=Driver::new(j["seed"].as_u64().unwrap() as u32);
    let mut frame=d.observe();
    let mut rooms:Vec<Value>=vec![];
    let mut fights:Vec<Value>=vec![];
    let mut fp=0u64;
    let mut maps=json!({});
    let mut previous=None;
    for (step,z) in j["tape"].as_array().unwrap().iter().enumerate(){
        let n=z.as_u64().unwrap() as usize;
        let v=frame.view();
        let k=(0..v.menu.len()).find(|&k|frame.native_index(k)==Some(n)).unwrap();
        let fight=d.environment().encounter().map(|e|(v.run.floor,e));
        if let Some((fl,(id,room,b)))=fight.filter(|x|Some(*x)!=previous){
            let mut entry=outer_value::snapshot(&d,&frame);
            let region=entry["region"].clone();
            if room!="Elite" && room!="Boss" {entry=Value::Null;}
            fights.push(json!({"i":step,"act":v.run.act,"floor":fl,"room":room,"enc":id,"boss":b,
                "reg":region,"before":resources(v),"drinks":0,"state":entry}));
        }
        if let RunAction::Move{col}=v.menu[n]{
            if let Some(r)=rooms.last_mut(){r["end"]=resources(v);}
            let ix=v.offers.map_moves.iter().find(|m|m.0==col).unwrap().1;
            let key=v.run.act.to_string();
            if j["map"]==true {maps[&key]=json!(v.map);}
            rooms.push(json!({"i":step,"act":v.run.act,"room":v.map[ix].1,"node":ix,"pre":resources(v)}));
        }
        if fight.is_some() && matches!(v.menu[n],RunAction::DrinkPotion{..}){
            let f=fights.last_mut().unwrap();f["drinks"]=json!(f["drinks"].as_u64().unwrap()+1);
        }
        let next=d.step(&frame,k).unwrap();
        let death=d.environment().outcome()==Some(Outcome::Death);
        let g=next.view();
        if fight.is_some() && (death || d.environment().encounter().map(|e|(g.run.floor,e))!=fight){
            let f=fights.last_mut().unwrap();
            f["post"]=resources(g);f["win"]=json!(!death);
            if death{f["post"][0]=json!(0);}
        }
        if let Some(r)=rooms.last_mut(){
            if r["i"]==step{r["fl"]=json!(g.run.floor);}
            if death{r["dead"]=json!(true);}
        }
        frame=next;previous=fight;fp=fp.rotate_left(7)^n as u64;
    }
    if let Some(r)=rooms.last_mut(){r["end"]=resources(frame.view());}
    json!({"fp":fp,"end":outer_value::snapshot(&d,&frame),"death":d.environment().outcome()==Some(Outcome::Death),
           "rooms":rooms,"fights":fights,"maps":maps})
}
fn main(){
    let mut out=io::BufWriter::new(io::stdout().lock());
    for l in io::stdin().lock().lines(){
        let v:Value=serde_json::from_str(&l.unwrap()).unwrap();
        let result=std::panic::catch_unwind(||read(&v)).unwrap_or(Value::Null);
        serde_json::to_writer(&mut out,&result).unwrap();writeln!(out).unwrap();out.flush().unwrap();
    }
}
