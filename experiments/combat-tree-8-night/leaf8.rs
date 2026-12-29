//! Optional residual quote on one legal continuation to a NNUE-5 stopping point.
//! Uses a separately blinded deferred deck; the only native access is to whitelisted displays.
use super::*;
use tactics8::*;
use std::panic::{AssertUnwindSafe,catch_unwind,resume_unwind};
include!("nativefacts.rs");
include!("memory5.inc");
static MODEL:std::sync::OnceLock<online5::Reader5>=std::sync::OnceLock::new();
pub fn init(){
    MODEL.get_or_init(||online5::Reader5::open(&std::env::var("T8_HORIZON_MODEL").unwrap()));
}
fn barrier(_:&sts2_core::CombatState,n:i32,_:bool){
    if n == -12 {resume_unwind(Box::new("rep12-c"))}
}
pub fn horizon(d:&Driver,penalty:f64,pot:f64)->Res<(f64,usize,usize,usize)>{
    quote(d,None,penalty,pot)
}
pub fn quote(d:&Driver,fixed:Option<(&Frame,usize)>,penalty:f64,pot:f64)->Res<(f64,usize,usize,usize)>{
    use sts2_core::{REP12_SPECULATIVE as spec,REP12_OPEN as open,REP12_KNOWN as known,combat_loop::REP9B_PRE_DRAW as tap};
    let mut clean=Driver::from_environment(d.environment().search_copy(2015));
    let mut f=clean.observe();
    if let Some((g,_))=fixed{
        let a=f.view();let b=g.view();
        if a.combat!=b.combat||a.menu!=b.menu||a.masked!=b.masked{return Ok((0.,0,0,1))}
    }
    let hp=f.view().combat.unwrap().hp;
    let mut fee=0.;
    for depth in 1..=16{
        let v=f.view();let b=v.combat.unwrap();let t=b.turn;
        let idx=if depth==1&&fixed.is_some(){fixed.unwrap().1}else{*order(&f,0,1).first().ok_or("nnue5-empty")?};
        let action=v.menu[idx];fee+=cost(b,action)*pot;
        let(src,tgt)=match action {
            Action::EndTurn=>("end",None),
            Action::PlayCard{hand_idx,target}=>(&b.hand[hand_idx].kind[..],target),
            Action::DrinkPotion{potion_slot,target}=>(potion(b,potion_slot),target),
            _=>("choice",None)
        };
        let src=src.to_string();
        assert!(!spec.with(|v|v.replace(true)));open.with(|v|v.set(true));tap.with(|v|v.set(Some(barrier)));
        let y=catch_unwind(AssertUnwindSafe(||step(&mut clean,&f,idx)));
        spec.with(|v|v.set(false));open.with(|v|v.set(false));tap.with(|v|v.set(None));known.with(|v|v.set(0));
        let kind=match y{
            Ok(a)=>{
                f=a?;
                if let Some(after)=f.view().combat{
                    if after.choice.is_some(){"choice"}
                    else if after.turn!=t||matches!(action,Action::EndTurn){"turn"}
                    else{continue}
                }else{
                    let life=if clean.environment().outcome()==Some(Outcome::Death){0}else{f.view().run.hp};
                    return Ok(((hp-life)as f64+fee+if life==0{155.}else{0.},depth,0,0))
                }
            }
            Err(e)=>{
                if let Some(q)=e.downcast_ref::<sts2_core::OpenSettled>(){return Ok(((hp-q.0)as f64+fee,depth,0,0))}
                match e.downcast_ref::<&str>(){
                    Some(&"rep12-c")=>"start",Some(&"rep12-draw")=>"draw",Some(&"rep12-chance")=>"random",_=>resume_unwind(e)
                }
            }
        };
        // Original public counters, retained slots, visible countdowns. No stream or hidden pile reads.
        let Some(s)=clean.environment().cd_native().combat.as_ref()else{return Ok((0.,depth,0,1))};
        if s.is_over{return Ok((0.,depth,0,1))}
        let after=spire_engine::public::board(s);
        if after.terminal.is_some()||pending(&after){return Ok((0.,depth,0,1))}
        // H2 has no per-card owed-count tap. Record this approximation explicitly.
        let owed=if kind=="draw"{1}else{-1};
        let obs=native_facts(&json!(after),&memory(s,owed),kind,&src,tgt.map_or(-1,|j|j as i32));
        let (paid,risk)=MODEL.get().unwrap().predict(&obs,true,false);
        let y=paid as f64+penalty*risk as f64;
        let heal=if relic(&after,"BurningBlood"){(6.0_f64).min((after.max_hp-after.hp)as f64+paid as f64)}else{0.};
        let q=(hp-after.hp)as f64+fee+y-heal*(1.-risk as f64);
        assert!(q.is_finite());return Ok((q,depth,1,0))
    }
    Ok((0.,16,0,1))
}
