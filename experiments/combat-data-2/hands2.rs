//! Extra offline proof. No policy calls or output of private identifiers.
use serde_json::{json, Value};
use spire_engine::{entity_input::{Driver,Frame}, environment::Outcome};
use std::io::{self, BufRead, Write};
use std::cell::RefCell;

thread_local! {
    static EVENTS: RefCell<Vec<Value>> = RefCell::new(Vec::new());
    static ORIGIN: RefCell<(Vec<u32>,usize)> = RefCell::new((vec![],0));
}

fn cut(s:&sts2_core::CombatState,marker:i32,_:bool){
    if marker != -12 {return;}
    EVENTS.with_borrow_mut(|v|v.push(json!(spire_engine::public::boundary_board(s))));
    ORIGIN.with_borrow_mut(|p|*p=(s.player.hand.iter().map(|x|x.get()).collect(),s.cards.len()));
    sts2_core::DATA2_DRAWS.with_borrow_mut(|v| *v=Some(vec![]));
}
fn step(d:&mut Driver,f:&Frame,j:usize)->Result<Frame,String>{
    let k=(0..f.view().menu.len()).find(|&i|f.native_index(i)==Some(j)).ok_or("native binding")?;
    d.step(f,k).map_err(|e|format!("{e:?}"))
}
fn follow(v:&Value)->Result<Value,String>{
    let mut d=Driver::new(v["seed"].as_u64().unwrap().try_into().unwrap());
    let mut f=d.observe();
    for a in v["prefix"].as_array().unwrap(){
        f=step(&mut d,&f,a.as_u64().unwrap()as usize)?;
    }
    let mut trail=vec![];
    for (i,op) in v["actions"].as_array().unwrap().iter().enumerate(){
        let j=op[0].as_u64().unwrap()as usize;
        if f.view().masked==Some(j) || format!("{:?}",f.view().menu[j])!=op[1].as_str().unwrap(){
            return Err("menu".to_owned());
        }
        sts2_core::combat_loop::REP9B_PRE_DRAW.with(|slot|slot.set(Some(cut)));
        let next=step(&mut d,&f,j);
        sts2_core::combat_loop::REP9B_PRE_DRAW.with(|slot|slot.set(None));
        let cuts=EVENTS.with_borrow_mut(std::mem::take);
        let draws=sts2_core::DATA2_DRAWS.with_borrow_mut(Option::take);
        f=next?;
        if !cuts.is_empty(){
            let mut hand=Value::Null;
            let mut kinds=vec![];
            let drawn=draws.unwrap();
            if let (Some(b),Some(ids))=(f.view().combat,d.environment().data2_hand()) {
                if ids.len()!=b.hand.len(){return Err("hand".to_owned());}
                hand=json!(b.hand);
                let (had,allocated)=ORIGIN.with_borrow_mut(std::mem::take);
                for uid in ids{
                    let mut flags=0u8;
                    if had.contains(&uid){flags|=1;}
                    if drawn.contains(&uid){flags|=2;}
                    if uid as usize>allocated{flags|=4;}
                    kinds.push(flags);
                }
            }
            trail.push(json!([i,cuts,hand,kinds,drawn.len()]));
        }
    }
    let hp=if d.environment().outcome()==Some(Outcome::Death){0}else{f.view().run.hp};
    Ok(json!({"steps":trail,"end":hp}))
}
fn main(){
    let mut out=io::BufWriter::new(io::stdout().lock());
    for row in io::stdin().lock().lines(){
        let q:Value=serde_json::from_str(&row.unwrap()).unwrap();
        let response=follow(&q).unwrap_or_else(|e|json!({"error":e}));
        serde_json::to_writer(&mut out,&response).unwrap();
        writeln!(out).unwrap();
        out.flush().unwrap();
    }
}
