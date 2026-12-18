//! Read-only physical tape projection. No search, decisions, resampling or assists.
use serde_json::{Value,json};
use spire_engine::{entity_input::{Driver,View},environment::Outcome,outer_value};
use std::io::{self,BufRead,Write};
thread_local! {static C: std::cell::RefCell<Vec<Value>>=const{std::cell::RefCell::new(Vec::new())};}
fn observe(s:&sts2_core::CombatState,m:i32,_:bool){
    if m == -12 {
        let ids:Vec<_>=s.enemy_uids.iter().map(|u|u.0.get()).collect();
        C.with(|b|b.borrow_mut().push(json!([spire_engine::public::boundary_board(s),ids])));
    }
}
fn hp(v:View)->i32 {v.combat.map_or(v.run.hp,|b|b.hp)}
fn resources(v:View)->Value {json!([v.combat.map_or(v.run.max_hp,|b|b.max_hp),v.run.gold,v.run.relics,v.run.potions])}
fn replay(seed:u32,tape:&[Value])->Value{
    let mut d=Driver::new(seed);
    let mut frame=d.observe();
    let mut prev=None;
    let mut fights=Vec::new();
    let mut f=Value::Null;
    let mut count=0;
    let mut fp=0u64;
    let mut victory=false;
    let mut death=false;
    let mut ids=Vec::new();
    for (i,a) in tape.iter().enumerate(){
        assert!(!death && !victory);
        let raw=a.as_u64().unwrap() as usize;
        let Some(legal)=(0..frame.view().menu.len()).find(|&k|frame.native_index(k)==Some(raw)) else{
            return json!({"failure":"binding","step":i});
        };
        let v=frame.view();
        let fight=v.combat.map(|_|(v.run.floor,d.environment().encounter()));
        let keep=fight.is_some() && v.run.act>=2;
        if fight.is_some() && prev!=fight{
            count+=1;
            if keep {
                assert!(f.is_null());
                let (enc,room,boss)=fight.unwrap().1.unwrap();
                ids=d.environment().roster_identity().unwrap();
                f=json!({"floor":v.run.floor,"enc":enc,"room":room,"boss":boss,"entry_step":i,
                    "permanent":outer_value::snapshot(&d,&frame),"deck":v.run.deck,
                    "before":resources(v),"entry":hp(v),"opening":v.combat.unwrap(),"actions":[],
                    "potions":0,"cs":[],"roster":[[i,ids]]});
            }
        }
        if keep{
            let live=d.environment().roster_identity().unwrap();
            if ids!=live{
                ids=live;
                f["roster"].as_array_mut().unwrap().push(json!([i,ids]));
            }
            let name=format!("{:?}",v.menu[raw]);
            if name.starts_with("DrinkPotion"){f["potions"]=json!(f["potions"].as_u64().unwrap()+1);}
            f["actions"].as_array_mut().unwrap().push(json!([i,raw,name]));
            sts2_core::combat_loop::REP9B_PRE_DRAW.with(|tap|tap.set(Some(observe)));
        }
        let next=d.step(&frame,legal);
        sts2_core::combat_loop::REP9B_PRE_DRAW.with(|tap|tap.set(None));
        let next=match next {Ok(n)=>n,Err(e)=>return json!({"failure":format!("{e:?}"),"step":i})};
        if keep{C.with(|b|for pair in b.borrow_mut().drain(..){
            f["cs"].as_array_mut().unwrap().push(json!([i,pair[0],pair[1]]));
        });}
        fp=fp.rotate_left(7)^raw as u64;
        let v=next.view();
        death=d.environment().outcome()==Some(Outcome::Death);
        victory=d.environment().outcome()==Some(Outcome::Victory);
        let after=v.combat.map(|_|(v.run.floor,d.environment().encounter()));
        if keep && (fight!=after || death || victory) {
            f["after"]=resources(v);
            f["hp"]=json!(if death {0}else{hp(v)});
            f["win"]=json!(!death);
            fights.push(f.take());
        }
        frame=next;
        prev=fight;
    }
    let v=frame.view();
    json!({"seed":seed,"fingerprint":fp,"count":count,"fights":fights,"steps":tape.len(),
           "open":!f.is_null(),"death":death,"victory":victory,"end":outer_value::snapshot(&d,&frame),
           "ending":[v.run.act,v.run.floor,if death {0}else{hp(v)}]})
}
fn main(){
    let mut out=io::BufWriter::new(io::stdout().lock());
    for l in io::stdin().lock().lines(){
        let j:Value=serde_json::from_str(&l.unwrap()).unwrap();
        let r=replay(j["seed"].as_u64().unwrap().try_into().unwrap(),j["tape"].as_array().unwrap());
        serde_json::to_writer(&mut out,&r).unwrap();
        writeln!(out).unwrap();out.flush().unwrap();
    }
}
