//! Static pre-room adapter only. No Driver, combat start, draws or actions.
use serde::{Deserialize,Serialize};
use serde_json::{Value,json};
use std::{collections::BTreeMap,io::{self,BufRead,Write}};
use sts2_core::{CardUid,GameVersion,RelicId,runstate::RunState,cards::{Card,CardId,EnchantmentId},potions::CharacterId};
use sts2_content::{encounters,cards::spec_index};
const VER:GameVersion=GameVersion::V0_113_0;
fn candidates()->BTreeMap<String,Card>{
    sts2_content::cards::dispatch::ensure_installed();
    let mut out=BTreeMap::new();
    for id in CardId::all_for(VER){
        let Some(base)=sts2_core::build_card_for_version(id,false,VER) else {continue};
        if base.card_id!=id{continue}
        for en in ["","Swift=1"]{
            let mut c=base;
            if !en.is_empty(){c.enchantments.push((EnchantmentId::Swift,1));}
            out.insert(format!("{id:?}|0|{en}"),c);
            if c.is_upgradable() && c.upgrade_for(VER) && c.upgrade_level()==1{
                out.insert(format!("{id:?}|smith|{en}"),c);
                if let Some(mut u)=sts2_core::build_card_for_version(id,true,VER){
                    if !en.is_empty(){u.enchantments.push((EnchantmentId::Swift,1));}
                    if u.card_id==id && u.upgrade_level()==1{out.insert(format!("{id:?}|1|{en}"),u);}
                }
            }
        }
    }
    out
}
fn metadata(db:&BTreeMap<String,Card>)->Vec<Value>{
    db.iter().map(|(k,c)|{
        let rarity=spec_index::rarity_for_card_id_in(c.card_id,VER).map(|r|format!("{r:?}"));
        let up=if c.upgrade_level()==0 && c.is_upgradable(){db.keys().position(|s| s==&k.replace("|0|","|smith|"))}else{None};
        json!({"token":k,"name":format!("{:?}",c.card_id),"level":c.upgrade_level(),"cost":c.local_cost(),
            "base":c.base_cost(),"rarity":rarity,"kind":format!("{:?}",c.card_type),"up":up,
            "ench":k.split('|').last().unwrap(),"x":c.is_x_cost()})
    }).collect()
}
#[derive(Serialize,Deserialize,Debug,PartialEq)]
#[serde(deny_unknown_fields)]
struct Entry{
    act:u8,floor:i32,region:String,boss:String,character:String,asc:u8,hp:i32,cap:i32,
    relics:Vec<String>,potions:Vec<String>,slots:i32,gold:i32,deck:Vec<(u32,usize)>
}
fn wire(act:u8,gold:i32,ids:&[usize])->Entry{
    let (region,boss,floor)=if act==1{("Overgrowth","CEREMONIAL_BEAST_BOSS",15)}else{("Hive","KAISER_CRAB_BOSS",30)};
    Entry{act,floor,region:region.into(),boss:boss.into(),character:"Ironclad".into(),asc:10,hp:64,cap:80,
          relics:vec!["BurningBlood".into()],potions:vec![],slots:2,gold,deck:ids.iter().enumerate().map(|(i,id)|((i+1) as u32,*id)).collect()}
}
fn load(e:&Entry,db:&[Card],s:&mut RunState)->Result<(),&'static str>{
    if !matches!(e.act,1|2) || e.gold<0 || e.deck.len()<11 || e.hp<1 || e.hp>e.cap {return Err("resources")}
    let keys:Vec<_>=e.deck.iter().map(|(_,v)|*v).collect();
    if *e!=wire(e.act,e.gold,&keys){return Err("context_or_uid")}
    if (if e.act==1{encounters::act1_overgrowth::find(&e.boss)}else{encounters::act2_hive::find(&e.boss)}).is_none(){
        return Err("unknown_room")
    }
    s.game_version=VER;s.ascension_level=e.asc;s.character_id=CharacterId::Ironclad;
    s.current_hp=e.hp;s.max_hp=e.cap;s.gold=e.gold;s.max_potion_slots=e.slots;
    s.act_index=e.act;s.total_floor=e.floor;s.act_floor=if e.act==1{15}else{14};
    s.relics.clear();s.relics.push(RelicId::BurningBlood);s.potions.clear();s.potion_slot_indices.clear();
    s.master_deck.clear();
    for (uid,code) in &e.deck{
        let mut c=*db.get(*code).ok_or("unknown_card")?;
        c.uid=CardUid::new(*uid).ok_or("zero_uid")?;
        if c.upgrade_level()>c.max_upgrade_level(){return Err("level")}
        s.master_deck.push(c);
    }
    Ok(())
}
fn main(){
    let db=candidates();
    if std::env::args().nth(1).as_deref()==Some("catalog"){
        println!("{}",json!({"cards":metadata(&db),"fixtures":[wire(1,99,&[]),wire(2,99,&[])]}));return
    }
    let cards:Vec<_>=db.values().copied().collect();
    let mut a=RunState::new();let mut b=RunState::new();
    let mut out=io::BufWriter::new(io::stdout().lock());
    for line in io::stdin().lock().lines(){
        let (act,gold,idx):(u8,i32,Vec<usize>)=serde_json::from_str(&line.unwrap()).unwrap();
        let w=wire(act,gold,&idx);
        if let Err(err)=load(&w,&cards,&mut a){writeln!(out,"{err}").unwrap();continue}
        let raw=serde_json::to_vec(&w).unwrap();
        let v:Entry=serde_json::from_slice(&raw).unwrap();
        assert_eq!(v,w);
        load(&v,&cards,&mut b).unwrap();
        assert_eq!(a.master_deck,b.master_deck);
        assert_eq!(a.current_hp,b.current_hp);assert_eq!(a.max_hp,b.max_hp);assert_eq!(a.gold,b.gold);
        assert_eq!(a.total_floor,b.total_floor);assert_eq!(a.act_index,b.act_index);
        assert_eq!(a.relics,b.relics);assert_eq!(a.potions,b.potions);
        assert_eq!(a.upgradable_deck_cards(),b.upgradable_deck_cards());
        if std::env::args().nth(1).as_deref()==Some("show"){
            out.write_all(&raw).unwrap();writeln!(out).unwrap()
        }else{writeln!(out,"ok {} {}",a.master_deck.len(),a.upgradable_deck_cards().len()).unwrap()}
    }
}
