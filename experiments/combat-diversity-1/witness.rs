//! Separate physical replay. Discard speculative observer output before every real step.
use serde_json::{Value,json};
use std::io::{self,BufRead,Write};
use spire_engine::{entity_input::Driver,outer_value,environment::Outcome};
use sts2_core::{RunAction,cd1_push,cd1_take};
thread_local!{static B:std::cell::RefCell<Vec<Value>>=const{std::cell::RefCell::new(Vec::new())};}
fn boundary(s:&sts2_core::CombatState,m:i32,_:bool){
    if m== -12{
        cd1_push("C".to_string());
        B.with(|v|v.borrow_mut().push(json!(spire_engine::public::boundary_board(s))));
    }
}
fn observe(q:&Value)->Value{
    cd1_take();B.with(|b|b.borrow_mut().clear());
    let mut d=Driver::new(q["seed"].as_u64().unwrap() as u32);
    let mut f=d.observe();
    for a in q["prefix"].as_array().unwrap(){
        cd1_take();
        let i=(0..f.view().menu.len()).find(|&i|f.native_index(i)==Some(a.as_u64().unwrap() as usize)).unwrap();
        f=d.step(&f,i).unwrap();
    }
    let first=cd1_take();let mut rows=vec![];
    let root=json!({"entry":outer_value::snapshot(&d,&f),"opening":f.view().combat,"fields":d.environment().cd_fields(),
        "legal":f.view().menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>(),"mask":f.view().masked});
    for (t,x) in q["tape"].as_array().unwrap().iter().enumerate(){
        let raw=x.as_u64().unwrap() as usize;
        let v=f.view();let b=v.combat.unwrap();
        let local=(0..v.menu.len()).find(|&k|f.native_index(k)==Some(raw)).unwrap();
        let mut cards=vec![];
        for (k,a) in v.menu.iter().enumerate(){
            if v.masked!=Some(k){if let RunAction::PlayCard{hand_idx,..}=a{cards.push((k,*hand_idx as usize));}}
        }
        let mut paths=vec![];
        if let Some(options)=q["paths"][t.to_string()].as_array(){
            for seq in options{paths.push(route_bindings(&d,seq));}
        }
        cd1_take();
        let hand:Vec<_>=b.hand.iter().map(|c|(&c.kind,c.level,&c.card_type,c.cost)).collect();
        let s=d.environment().cd_native().combat.as_ref().unwrap();
        let ids:Vec<_>=s.player.hand.iter().map(|u|sts2_core::cd1_uid(s,Some(*u))).collect();
        let mut r=json!({"raw":raw,"name":format!("{:?}",v.menu[raw]),"hand":hand,"ids":ids,"cards":cards,
            "turn":b.turn,"hp":b.hp,"energy":b.energy,"block":b.block,"powers":b.powers,"paths":paths});
        sts2_core::combat_loop::REP9B_PRE_DRAW.with(|tap|tap.set(Some(boundary)));
        f=d.step(&f,local).unwrap();
        sts2_core::combat_loop::REP9B_PRE_DRAW.with(|tap|tap.set(None));
        r["events"]=json!(cd1_take());
        r["cs"]=B.with(|b|json!(std::mem::take(&mut *b.borrow_mut())));
        rows.push(r);
    }
    let death=d.environment().outcome()==Some(Outcome::Death);
    assert!(death || f.view().combat.is_none());
    json!({"first":first,"root":root,"rows":rows,"end":outer_value::snapshot(&d,&f),"death":death})
}
fn main(){
    let mut out=io::BufWriter::new(io::stdout().lock());
    for line in io::stdin().lock().lines(){
        let q:Value=serde_json::from_str(&line.unwrap()).unwrap();
        let r=std::panic::catch_unwind(||observe(&q)).unwrap_or(json!({"failure":"event replay"}));
        serde_json::to_writer(&mut out,&r).unwrap();writeln!(out).unwrap();out.flush().unwrap()
    }
}
