//! Trusted replay adapter. The policy receives a freshly randomized planning world
//! and the current public observation, never the command, a physical seed or the tape.
use serde_json::{Value as V,json};
use std::io::{BufRead,Write};
use std::time::Instant;
use spire_engine::{entity_input::{Driver,Frame},environment::{Environment,Outcome},public::Board};
use sts2_core::{run_manager::RunAction as Action, damage_trace as tr};
type Res<T>=Result<T,String>;
fn key(f:&Frame)->u64{
    let v=f.view();
    let actions=v.menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>();
    let gate=serde_json::to_vec(&(v.combat,&v.run.deck,&actions,v.masked)).unwrap();
    gate.iter().fold(14695981039346656037u64,|h,x|(h^(*x as u64)).wrapping_mul(1099511628211))
}
fn local(f:&Frame,j:usize)->Res<usize>{
    let k=j-usize::from(f.view().masked.is_some_and(|m|m<j));
    (f.native_index(k)==Some(j)).then_some(k).ok_or("illegal".to_string())
}
fn step(d:&mut Driver,f:&Frame,j:usize)->Res<Frame>{
    let k=local(f,j)?;
    d.step(f,k).map_err(|s|format!("step-{s:?}"))
}

fn replay(q:&V)->Res<(Driver,Frame)>{
    let mut d=Driver::new(q["seed"].as_u64().unwrap()as u32);
    let mut f=d.observe();
    for j in q["prefix"].as_array().unwrap(){f=step(&mut d,&f,j.as_u64().unwrap()as usize)?}
    if f.view().combat.is_none() || f.view().run.act>2{return Err("no-combat".into())}
    Ok((d,f))
}
fn visible(f:&Frame)->V{
    let v=f.view();
    json!({"board":v.combat,"deck":v.run.deck,"menu":v.menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>(),"mask":v.masked})
}
fn real(d:&mut Driver,f:&Frame,j:usize)->Res<(Frame,Vec<(i32,i32)>)>{
    tr::clear();tr::set_armed(true);let next=step(d,f,j);tr::set_armed(false);
    assert_eq!(tr::dropped(),0);
    let events=tr::take().into_iter().filter(|e|e.target_id=="rep9d_hp").map(|e|(e.hp_before,e.hp_after)).collect();
    Ok((next?,events))
}

mod facts5;
mod definitions5;
mod online5;
mod nn9;
mod kernel9;
mod e58;
use sts2_core::{CombatState as State,Action as Op,lattice9 as law,algebra9};
use spire_engine::public::board;
use std::collections::{BTreeMap,HashSet};
use std::rc::Rc;
fn ns(t:Instant)->u64{t.elapsed().as_nanos()as u64}
mod por9;
// Offline ledger endpoint, no model, menu selection or policy call.
fn account(q:&V)->Res<V>{
 let (mut d,mut f)=replay(q)?;
 let mut events=vec![];let mut keys=vec![];let mut losses=vec![];let mut steps=vec![];
 for j in q["ledger"].as_array().unwrap(){
  let id=j.as_u64().unwrap()as usize;let k=key(&f);keys.push(k);
  if q["views"]==true{steps.push(visible(&f))}
  tr::clear();tr::set_armed(true);f=step(&mut d,&f,id)?;tr::set_armed(false);assert_eq!(tr::dropped(),0);
  let mut loss=0;
  for v in tr::take().into_iter().filter(|v|v.target_id=="rep9d_hp"){
   let paid=(v.hp_before-v.hp_after).max(0);loss+=paid;
   events.push((keys.len()-1,v.dealer,v.source,paid,v.hp_before,v.hp_after));
  }
  losses.push(loss);
 }
 if f.view().combat.is_some()&&d.environment().outcome().is_none(){return Err("partial ledger".into())}
 let hp=if d.environment().outcome()==Some(Outcome::Death){0}else{f.view().run.hp};
 Ok(json!({"hp":hp,"events":events,"keys":keys,"fees":losses,"views":steps}))
}
fn run(q:&V)->Res<V>{
 if q["ledger"].is_array(){return account(q)}
 law::DISABLE.with(|v|v.set(q["closed"]==true));
 let clock=Instant::now();let (mut d,mut f)=replay(q)?;let restore=ns(clock);
 let b=f.view();let info=json!({"act":b.run.act,"floor":b.run.floor,"key":key(&f),"enc":d.environment().encounter(),"first":visible(&f)});
 let depth=q["depth"].as_u64().unwrap_or(7)as usize;let fuel=q["fuel"].as_u64().unwrap_or(58000);
 let mut tape=Vec::new();let mut rows=Vec::new();let mut paid=0;let mut drinks=0;let mut discards=0;
 let begin=Instant::now();let mut pending=std::collections::VecDeque::<usize>::new();
 for step_id in 0..400{
  let start=Instant::now();
  let pos=kernel9::project(&d,&f,q["audit_salt"].as_u64())?;
  let (j,s)=if let Some(i)=pending.pop_front(){(i,V::Null)}else{
   let (seq,s)=e58::decide(pos.clone(),depth,fuel,q["inspect"]==true,q["trace"]==true,q["closed"]==true)?;
   pending.extend(seq.into_iter());(pending.pop_front().unwrap(),s)
  };
  let elapsed=ns(start);let op=f.view().menu[j];let b=f.view().combat.unwrap();
  if q["once"]==true{return Ok(json!({"s":s,"a":j,"ns":elapsed,"entry":info}))}
  if matches!(op,Action::DrinkPotion{..}){drinks+=1}
  if matches!(op,Action::DiscardPotion{..}){discards+=1}
  // Check every prefix commitment on the current observation. A chip cannot
  // cross any unknown event; the actual physical edge is taken only here.
  let clock=Instant::now();
  let pred=kernel9::edge(&mut kernel9::Work::default(),&pos,&kernel9::menu(&pos.s)[j],None,0.)?;
  let (g,fees)=real(&mut d,&f,j)?;
  let loss=fees.iter().map(|&(x,y)|(x-y).max(0)).sum::<i32>();paid+=loss;
  let done=g.view().combat.is_none()||d.environment().outcome().is_some();
  if !pending.is_empty()&&(pred.stop.is_some()||done||pred.pos.s.pending_choice.is_some()){return Err(format!("crossed boundary {step_id}"))}
  if pred.stop.is_none()&&(!done&&(g.view().combat!=Some(&board(&pred.pos.s)))||pred.pos.s.is_over!=done||loss!=pred.pos.spent as i32){
    return Err(format!("public delta at {step_id} {op:?} {loss} {} terminal {done} {}",pred.pos.spent,pred.pos.s.is_over))
  }
  let card=if let Action::PlayCard{hand_idx,..}=op{Some(&b.hand[hand_idx])}else{None};
  rows.push(json!({"k":key(&f),"a":j,"op":format!("{op:?}"),"t":b.turn,"hp":b.hp,"paid":fees,"ns":elapsed,
    "live":ns(clock),"s":s,"card":card,"menu":f.view().menu.len(),"queue":pending.len(),"reveal":pred.stop}));
  tape.push(j);f=g;
  if done{
   let hp=if d.environment().outcome()==Some(Outcome::Death){0}else{f.view().run.hp};
   return Ok(json!({"entry":info,"rows":rows,"restore_ns":restore,"wall":ns(begin),"tape":tape,"won":hp>0,"hp":hp,
      "paid":paid,"drinks":drinks,"discards":discards}))
  }
 }
 Err("limit".into())
}
fn main(){
 nn9::init();
 std::thread::Builder::new().stack_size(24<<20).spawn(||{
  for line in std::io::stdin().lock().lines(){
   let input:V=serde_json::from_str(&line.unwrap()).unwrap();
   let x=run(&input).unwrap_or_else(|s|json!({"gap":s}));
   assert!(Environment::take_assists().is_empty());
   println!("{x}");std::io::stdout().flush().unwrap();
  }
 }).unwrap().join().unwrap()
}
