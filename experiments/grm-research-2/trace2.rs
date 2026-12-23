//! Ex post instrument for existing native action tapes only. No policy callbacks.
use serde_json::{json,Value};
use spire_engine::{entity_input::Driver,environment::Outcome,outer_value,public::Board};
use sts2_core::run_manager::RunAction;
use std::io::{self,BufRead,Write};

fn vuln(v: &Board)->i32 {
    v.enemies.iter().filter(|e|e.hp>0).flat_map(|e|e.powers.iter())
        .filter(|(k,_)|k=="Vulnerable").map(|x|x.1.max(0)).sum()
}
fn live(v: &Board)->usize {v.enemies.iter().filter(|e|e.hp>0).count()}
fn replay(j:&Value)->Value {
    let mut d=Driver::new(j["seed"].as_u64().unwrap() as u32);
    let mut frame=d.observe();
    let mut events=vec![];let mut fights=vec![];let mut prev=None;let mut fp=0u64;
    let after=j["t"].as_u64().unwrap() as usize;
    for (i,x) in j["tape"].as_array().unwrap().iter().enumerate(){
        let n=x.as_u64().unwrap() as usize;
        let v=frame.view();
        let k=(0..v.menu.len()).find(|&k|frame.native_index(k)==Some(n)).unwrap();
        let f=d.environment().encounter().map(|e|(v.run.floor,e));
        if let Some((fl,(id,room,_)))=f.filter(|&a|Some(a)!=prev){
            fights.push(json!([i,v.run.act,fl,id,room,v.combat.unwrap().hp,
                               v.run.deck.iter().filter(|c|c.kind=="Tremble").count()]));
        }
        let next=d.step(&frame,k).unwrap();
        if let (true,Some(b),Some(_))=(i>after,v.combat,f){
            let hand=b.hand.iter().any(|c|c.kind=="Tremble");
            let legal=v.menu.iter().enumerate().any(|(idx,a)|v.masked!=Some(idx)&&
                 matches!(a,RunAction::PlayCard{hand_idx,..}if b.hand[*hand_idx].kind=="Tremble"));
            if hand||matches!(&v.menu[n],RunAction::PlayCard{..}){
                let card=if let RunAction::PlayCard{hand_idx,..}=&v.menu[n]{Some(&b.hand[*hand_idx])}else{None};
                let g=next.view().combat;
                events.push(json!([fights.len()-1,i,b.turn,hand,legal,
                     card.map(|c|&c.kind),card.map(|c|&c.card_type),card.map(|c|c.level),
                     b.energy,g.map(|t|t.energy),live(b),vuln(b),g.map(live),g.map(vuln),card.map(|c|c.cost)]));
            }
        }
        fp=fp.rotate_left(7)^n as u64;prev=f;frame=next;
    }
    json!({"fp":fp,"end":outer_value::snapshot(&d,&frame),"death":d.environment().outcome()==Some(Outcome::Death),
           "fights":fights,"events":events})
}
fn main(){
    let mut o=io::BufWriter::new(io::stdout().lock());
    for line in io::stdin().lock().lines(){
        let j:Value=serde_json::from_str(&line.unwrap()).unwrap();
        let v=std::panic::catch_unwind(||replay(&j)).unwrap_or(Value::Null);
        serde_json::to_writer(&mut o,&v).unwrap();writeln!(o).unwrap();o.flush().unwrap();
    }
}
