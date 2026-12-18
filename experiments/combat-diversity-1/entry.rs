// Appended only to isolated copies of environment.rs. No change to step, search or scoring.
use serde_json::{Value as CdValue,json as cd_json};
use sts2_core::{CardUid,GameVersion,RelicId,cards::Card,runstate::{Room,RoomType}};
const VER:GameVersion=GameVersion::V0_113_0;
const CRAB:&str="KAISER_CRAB_BOSS";
thread_local! {
    static SOURCE:std::cell::RefCell<Option<(u32,Vec<Card>)>>=const{std::cell::RefCell::new(None)};
    static CATALOG:Vec<Card>=cd_catalog();
}
impl Environment {
    pub fn cd_native(&self)->&RunManager{&self.rm}
    pub fn new(seed:u32)->Self{
        if let Some(path)=std::env::var_os("CD1_SLOT"){
            let v:CdValue=serde_json::from_slice(&std::fs::read(path).unwrap()).unwrap();
            if !v.is_null(){
                assert_eq!(v["seed"],seed);
                if v["standard"]==true{return Self::standard(&v)}
            }
        }
        Self::cd_base(seed)
    }
    pub fn natural(q:&CdValue)->crate::entity_input::Driver {
        use crate::entity_input::Driver;
        let mut d=Driver::from_environment(Self::cd_base(q["origin"].as_u64().unwrap() as u32));
        let mut f=d.observe();
        for act in q["prefix"].as_array().unwrap(){
            let raw=act.as_u64().unwrap() as usize;
            let i=(0..f.view().menu.len()).find(|k|f.native_index(*k)==Some(raw)).unwrap();
            f=d.step(&f,i).unwrap();
        }
        assert_eq!(d.environment().encounter().unwrap().1,"Boss");
        assert_eq!(f.view().run.act,2);
        d
    }
    pub fn standard(v:&CdValue)->Self{
        use sts2_core::run_rng_set::RunRngSet;
        let mut rm=crate::setup::new_run(0);
        rm.debug_park_at_act_entrance(2,30).unwrap();
        let mut deck:Vec<Card>=if v["origin"].is_number() {
            let key=v["origin"].as_u64().unwrap() as u32;
            SOURCE.with(|cell|{
                let mut source=cell.borrow_mut();
                if source.as_ref().map(|c|c.0)!=Some(key){
                    let d=Self::natural(v);
                    *source=Some((key,d.environment().rm.run_state.master_deck.clone()));
                }
                source.as_ref().unwrap().1.clone()
            })
        }else{
            CATALOG.with(|db|v["codes"].as_array().unwrap().iter().map(|k|db[k.as_u64().unwrap() as usize]).collect())
        };
        assert!(!deck.is_empty());
        for (i,c) in deck.iter_mut().enumerate(){
            assert!(c.upgrade_level()<=c.max_upgrade_level());
            c.uid=CardUid::new(i as u32+1).unwrap();
        }
        let rs=&mut rm.run_state;
        assert_eq!(rs.game_version,VER);assert_eq!(rs.ascension_level,10);
        rs.act_floor=14;rs.current_hp=64;rs.max_hp=80;rs.gold=99;
        rs.master_deck=deck.clone();rs.relics=vec![RelicId::BurningBlood];rs.relic_counters.clear();
        rs.potions.clear();rs.potion_slot_indices.clear();rs.max_potion_slots=2;
        rs.generated_rooms[1].boss_id=CRAB;
        rs.rng=RunRngSet::new_for(VER,v["key"].as_u64().unwrap());
        assert_eq!((rs.total_floor,rs.act_index),(30,2));
        rs.total_floor+=1;rs.act_floor+=1;
        rs.enter_room(Room::new(RoomType::Boss));
        let init=sts2_content::run_callbacks::ironclad_content_callbacks().build_combat_for_room.unwrap();
        let combat=init(rs,2,RoomType::Boss).unwrap();
        assert!(!combat.is_over);assert_eq!(rs.master_deck,deck);
        rm.debug_enter_combat(combat,RoomType::Boss);
        let env=Self{rm,opening:false,history:vec![],revision:identity()};
        assert_eq!(env.encounter(),Some((CRAB,"Boss",2)));env
    }
    pub fn cd_fields(&self)->CdValue{
        let run=&self.rm.run_state;
        cd_json!({"act":run.act_index,"floor":run.total_floor,"region":"Hive","enc":self.encounter(),
            "cards":run.master_deck.iter().map(|c|cd_json!([format!("{:?}",c.card_id),c.upgrade_level(),
            c.enchantments.iter().map(|(k,v)|format!("{k:?}={v}")).collect::<Vec<_>>().join(","),
            c.local_cost(),c.base_cost(),i32::from(c.is_x_cost())])).collect::<Vec<_>>()})
    }
}
fn cd_catalog()->Vec<Card>{
    use sts2_core::cards::{CardId,EnchantmentId};
    let mut out=std::collections::BTreeMap::new();
    sts2_content::cards::dispatch::ensure_installed();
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
    out.into_values().collect()
}
