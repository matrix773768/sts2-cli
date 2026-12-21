use sts2_core::*;
use sts2_core::cards::CardId;
use sts2_core::card_effects::*;
use sts2_core::event_log::{EventLogEntry,LogCreature};
use sts2_content::cards::{v0111::card_pod_for,spec_index::character_for_card_id};
use serde_json::json;
use std::io::{BufRead,Write};
use std::num::NonZeroU32;
const V:GameVersion=GameVersion::V0_113_0;
fn domain()->&'static [CardId]{
 static IDS:std::sync::OnceLock<Vec<CardId>>=std::sync::OnceLock::new();
 IDS.get_or_init(||CardId::all_for(V))
}
fn meta(){
 let pot=PotionKind::ALL.iter().chain(&PotionKind::V0111_ONLY).chain(&PotionKind::V0113_ONLY).map(|k|format!("{k:?}")).collect::<Vec<_>>();
 let rel=RelicId::all_for(V).into_iter().map(|k|format!("{k:?}")).collect::<Vec<_>>();
 let pow=PowerKind::all_for(V).into_iter().map(|k|format!("{k:?}")).collect::<Vec<_>>();
 println!("{}",json!({"core":SRC_HASH,"content":sts2_content::SRC_HASH,"version":format!("{V:?}"),"potions":pot,"powers":pow,"relics":rel}));
}
fn catalog(){
 let mut v=Vec::new();
 for (i,&id) in domain().iter().enumerate(){
  let mut forms=vec![];
  for up in [false,true]{
   let form=card_pod_for(id,up,V).map(|c|json!({
     "actual":format!("{:?}",c.card_id),"up":c.upgraded,"max":c.max_upgrade_level(),"cost":c.local_cost(),
     "attack":c.base_damage,"block":c.base_block,"kind":format!("{:?}",c.card_type),"target":format!("{:?}",c.target_type),
     "exhaust":card_exhausts_inst(&c),"ethereal":card_ethereal_inst(&c),"unplayable":card_unplayable_inst(&c),
     "retain":card_retain_inst(&c),"innate":card_innate_inst(&c)
   }));
   forms.push(form);
  }
  v.push(json!({"idx":i,"id":format!("{id:?}"),"wire":id.to_python_name(),"role":character_for_card_id(id).map(|k|format!("{k:?}")),"on":id.exists_in(V),"forms":forms}));
 }
 println!("{}",json!(v));
}
fn put(s:&mut CombatState,code:i32,draw:bool){
 let id=domain()[(code/2) as usize];
 assert!(id.exists_in(V));
 let mut c=card_pod_for(id,code%2==1,V).expect("pod");
 let uid=CardUid::new((s.cards.len()+1) as u32).unwrap();
 c.uid=uid;s.cards.push(c);
 if draw{s.player.draw.push(uid);}else{s.player.hand.push(uid);}
}
fn fixture(x:&[i32])->CombatState{
 let mut s=CombatState{rng:dotnet_rng::Rng::new(x[0]),game_version:V,..Default::default()};
 s.round=2;s.phase=CombatPhase::PlayerPlayPhase;
 s.player.character=Some(if x[1]%2==1{CharacterId::Silent}else{CharacterId::Ironclad});
 s.player.max_hp=80;s.player.current_hp=x[2];s.player.block=x[3];s.player.energy=x[4];s.player.max_energy=3;
 let a=NonZeroU32::new(1).unwrap();
 s.creatures.push(Creature{id:a,current_hp:x[5],max_hp:80,block:x[6],powers:Default::default(),species:Some(MonsterKind::Nibbit),intent:None,intent_history:Default::default(),monster_id:MonsterId("Nibbit"),ai:None});
 let e=CreatureUid(a);s.enemy_uids.push(e);
 let u=s.init_player_creature();
 for (ii,(k,&amt)) in [PowerKind::Strength,PowerKind::Dexterity,PowerKind::FeelNoPain,PowerKind::Juggernaut,PowerKind::Rupture,PowerKind::FeelNoPain].into_iter().zip(&x[7..13]).enumerate(){
  if amt!=0{apply_power_to_creature(&mut s,if ii==5{e}else{u},k,amt);}
 }
 if x[1]>=2{s.relics.push(Relic::new(NonZeroU32::new(1).unwrap(),RelicKind::CharonsAshes));}
 for &c in &x[14..]{put(&mut s,c,false);}
 for _ in 0..x[13]{put(&mut s,2*domain().iter().position(|&v|v==CardId::Wound).unwrap() as i32,true);}
 s.combat_log.event_log.set_recording(true);
 s
}
// route digits = immutable instance numbers. A nonterminal node is an immediate legal handoff.
// HP / block / energy are snapshots, events and piles are accumulated from the initial state.
fn visit(s:&CombatState,route:i32,rows:&mut Vec<Vec<i32>>,single:bool,verbose:bool){
 let legal=legal_actions(s);
 assert!(s.pending_choice.is_none());
 assert!(s.is_over || legal.iter().any(|a|*a==Action::EndTurn));
 let e=&s.creatures[0];let p=&s.player;
 let mut raw=0;let mut hits=0;let mut grants=0;
 let l=&s.combat_log.event_log;assert_eq!(l.dropped(),0);
 for r in l.rows(){
  match &r.entry{
   EventLogEntry::DamageReceived{receiver:LogCreature::Monster{..},unblocked,blocked,..}=>{raw+=unblocked+blocked;hits+=1;}
   EventLogEntry::BlockGained{receiver:LogCreature::Player(_),..}=>grants+=1,
   _=>()
  }
 }
 let mut mask=0;
 for a in &legal{if let Action::PlayCard{hand_index,..}=a{let id=p.hand[*hand_index as usize].0.get();assert!(id<=5);mask|=1<<(id-1);}}
 let mut row=vec![route,p.current_hp,p.block,p.energy,e.current_hp,e.block,s.player_power_amount(PowerKind::Strength),s.player_power_amount(PowerKind::Dexterity),s.player_power_amount(PowerKind::FeelNoPain),s.player_power_amount(PowerKind::Juggernaut),s.player_power_amount(PowerKind::Rupture),p.exhaust.len() as i32,p.hand.len() as i32,p.draw.len() as i32,p.discard.len() as i32,raw,hits,grants,mask,s.is_over as i32,s.count_player_powered_hits_this_turn() as i32];
 for pile in [&p.hand[..],&p.exhaust[..]]{row.push(pile.iter().fold(0,|m,u|m|(1<<(u.0.get()-1))));}

 let mut nxt=0usize;
 for (pos,r) in l.rows().iter().enumerate(){
  let (kind,id,quantity)=match &r.entry{
   EventLogEntry::CardExhausted{card,upgraded,..}=>{
    let uid=p.exhaust[nxt];nxt+=1;
    let c=&s.cards[uid.0.get() as usize-1];
    assert_eq!(c.card_id,*card);assert_eq!(c.upgraded,*upgraded);
    (1,uid.0.get() as i32,1)
   }
   EventLogEntry::DamageReceived{receiver:LogCreature::Monster{..},unblocked,blocked,..}=>(2,0,unblocked+blocked),
   EventLogEntry::BlockGained{receiver:LogCreature::Player(_),amount,..}=>(3,0,*amount),
   EventLogEntry::CardPlayStarted{..}=>(4,1,0),
   EventLogEntry::CardPlayFinished{..}=>(5,1,0),
   _=>continue
  };
  row.extend_from_slice(&[pos as i32,kind,id,quantity]);
 }
 assert_eq!(nxt,p.exhaust.len());
 row.extend_from_slice(&[-401,0,0,0]);
 for (pos,r) in l.rows().iter().enumerate(){
  if let EventLogEntry::DamageReceived{receiver:LogCreature::Monster{..},unblocked,blocked,..}=&r.entry{
   row.extend_from_slice(&[pos as i32,2,*unblocked,*blocked]);
  }
 }
  if verbose{eprintln!("route {route} {:?} {:?} {:?}",legal,row,l.rows());}
 rows.push(row);
 assert!(rows.len()<=326);
 if single && route!=0{return;}
 for a in legal{
  match a{
   Action::EndTurn=>(),
   Action::PlayCard{hand_index,target}=>{
    assert!(target==Some(0)||target.is_none());
    let id=p.hand[hand_index as usize].0.get() as i32;
    if single && id!=1{continue;}
    let mut t=s.clone();let r=apply(&mut t,a);
    assert!(matches!(r,StepResult::Advanced|StepResult::CombatWon|StepResult::CombatLost),"{r:?}");
    visit(&t,route*10+id,rows,single,verbose);
   }
   _=>panic!("outside deterministic domain"),
  }
 }
}
fn main(){
 sts2_content::cards::dispatch::ensure_installed();
 let mode=std::env::args().nth(1).unwrap();
 sts2_core::relic_effects::ensure_installed();
 if mode=="meta"{meta();return;}
 if mode=="catalog"{catalog();return;}
 let mut out=std::io::BufWriter::new(std::io::stdout().lock());
 for (i,line) in std::io::stdin().lock().lines().enumerate(){
  let x:Vec<i32>=line.unwrap().split_whitespace().map(|w|w.parse().unwrap()).collect();
  let mut rows=Vec::new();
  std::panic::set_hook(Box::new(move|h|eprintln!("line {i}: {h}")));
  visit(&fixture(&x),0,&mut rows,mode=="single",mode=="debug");
  serde_json::to_writer(&mut out,&rows).unwrap();writeln!(out).unwrap();
 }
}
