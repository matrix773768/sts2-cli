// Only the constructor is overlaid in isolated copies. Never inject information into a policy frame.
use serde_json::{Value as CdValue,json as cd_json};
use sts2_core::{CardUid,GameVersion,RelicId,cards::Card,run_rng_set::RunRngSet};
const VER:GameVersion=GameVersion::V0_113_0;
thread_local! {
    static READY:std::cell::RefCell<Option<(CdValue,Environment)>>=const{std::cell::RefCell::new(None)};
    static INFO:std::cell::RefCell<CdValue>=const{std::cell::RefCell::new(CdValue::Null)};
    static CATALOG:Vec<Card>=cd_catalog();
}
fn resources(r:&sts2_core::runstate::RunState)->CdValue{
    cd_json!({"hp":r.current_hp,"max":r.max_hp,"gold":r.gold,"act":r.act_index,"floor":r.total_floor,
        "ascension":r.ascension_level,"relics":r.relics.iter().map(|id|format!("{id:?}")).collect::<Vec<_>>(),
        "counters":format!("{:?}",r.relic_counters),"wax":format!("{:?}",r.wax_relics),"melted":format!("{:?}",r.melted_relics),
        "wuppy":r.wuppy_max_hp,"potions":r.potions.iter().map(|p|format!("{p:?}")).collect::<Vec<_>>(),
        "slots":r.potion_slot_indices,"belt":r.max_potion_slots,"storage":r.paels_tooth_stored.len(),
        "tome":format!("{:?}",r.dusty_tome_setup_card),"cursor":r.rng.combat_counter_fingerprint()})
}
impl Environment {
    pub fn cd_native(&self)->&RunManager{&self.rm}
    pub fn new(seed:u32)->Self{
        if let Some(path)=std::env::var_os("CD2_SLOT"){
            let v:CdValue=serde_json::from_slice(&std::fs::read(path).unwrap()).unwrap();
            if !v.is_null(){assert_eq!(v["seed"],seed);return Self::enter(&v)}
        }
        Self::cd_base(seed)
    }
    fn native(q:&CdValue,n:usize)->Self{
        let mut d=crate::entity_input::Driver::from_environment(Self::cd_base(q["origin"].as_u64().unwrap() as u32));
        let mut f=d.observe();
        for a in &q["prefix"].as_array().unwrap()[..n]{
            let raw=a.as_u64().unwrap() as usize;
            let i=(0..f.view().menu.len()).find(|k|f.native_index(*k)==Some(raw)).unwrap();
            f=d.step(&f,i).unwrap();
        }
        d.environment().clone()
    }
    fn pre(q:&CdValue)->(Self,RunAction){
        let path=q["prefix"].as_array().unwrap();
        let p=Self::native(q,path.len()-1);
        assert!(p.rm.phase()==Phase::MapChoice && p.rm.run_state.act_index==2,"not_map");
        assert_eq!(p.rm.run_state.total_floor+1,q["floor"].as_i64().unwrap() as i32);
        let action=p.rm.get_available_actions()[path.last().unwrap().as_u64().unwrap() as usize];
        assert!(matches!(action,RunAction::Move{..}),"not_move");(p,action)
    }
    pub fn inspect(q:&CdValue)->CdValue{
        let (p,a)=Self::pre(q);let r=&p.rm.run_state;
        let mut reject=vec![];
        if !r.paels_tooth_stored.is_empty() || r.relics.contains(&RelicId::PaelsTooth){reject.push("PaelsTooth");}
        if r.dusty_tome_setup_card.is_some(){reject.push("DustyTome");}
        if !r.pending_swipe_returns.is_empty()|| !r.pending_paels_tooth_picks.is_empty()|| !r.deck_select_picked.is_empty(){reject.push("pending");}
        if r.potions.len()!=r.potion_slot_indices.len()||r.potion_slot_indices.iter().copied().collect::<std::collections::BTreeSet<_>>().len()!=r.potions.len()
             ||r.potion_slot_indices.iter().any(|&v|i32::from(v)>=r.max_potion_slots){reject.push("slots");}
        assert_eq!(r.game_version,VER);assert_eq!(r.ascension_level,10);
        cd_json!({"resource":resources(r),"move":format!("{a:?}"),"reject":reject,
           "n":r.master_deck.len(),"placeholders":r.master_deck.iter().filter(|x|x.uid.get()==u32::MAX).count()})
    }
    pub fn enter(q:&CdValue)->Self{
        let hit=READY.with(|cell|cell.borrow().as_ref().filter(|v|v.0==*q).map(|v|v.1.clone()));
        if let Some(h)=hit{Self::reset_tap();return h}
        let (mut p,a)=Self::pre(q);
        let r=&mut p.rm.run_state;
        let before=resources(r);
        let mut deck=match q["mode"].as_str().unwrap(){
            "self"|"direct"=>r.master_deck.clone(),
            "other"=>Self::pre(&q["other"]).0.rm.run_state.master_deck.clone(),
            "codes"=>CATALOG.with(|db|q["codes"].as_array().unwrap().iter().map(|v|db[v.as_u64().unwrap() as usize]).collect()),
            _=>panic!("invalid mode")
        };
        if q["mode"]=="codes"||q["mode"]=="other"{
            assert!(r.paels_tooth_stored.is_empty() && !r.relics.contains(&RelicId::PaelsTooth) && r.dusty_tome_setup_card.is_none());
            assert!(r.pending_swipe_returns.is_empty() && r.pending_paels_tooth_picks.is_empty() && r.deck_select_picked.is_empty());
            for (i,c) in deck.iter_mut().enumerate(){c.uid=CardUid::new((i+1) as u32).unwrap();}
        }
        assert!(!deck.is_empty());
        if q["mode"]!="direct"{r.master_deck=deck.clone()}
        if q["bare"]==true{
            assert_eq!(q["mode"],"codes");
            r.current_hp=64;r.max_hp=80;r.gold=99;r.max_potion_slots=2;
            r.potions.clear();r.potion_slot_indices.clear();r.relics=vec![RelicId::BurningBlood];
            r.relic_counters.clear();r.wax_relics.clear();r.melted_relics.clear();r.wuppy_max_hp=0;
        }
        let effective=resources(r);
        if let Some(key)=q["battle"].as_u64(){
            // Native versioned RNGs only. Preserve encounter identity, run seed and all out-of-combat streams.
            let future=RunRngSet::new_for(VER,key);
            macro_rules! take {($($stream:ident),*)=>{$(r.rng.$stream=future.$stream;)*};}
            take!(shuffle,monster_ai,combat_targets,combat_card_selection,combat_energy_costs,combat_orbs,
                combat_card_generation,combat_potion_generation,niche);
            assert_eq!(r.rng.combat_counter_fingerprint(),[0;9]);
        }
        let cursor=r.rng.combat_counter_fingerprint();
        Self::reset_tap();
        if q["mode"]=="direct"{
            // Unmodified Driver from the historical seed, including its native last action.
            p=Self::native(q,q["prefix"].as_array().unwrap().len());
        }else{
            assert!(p.rm.phase()==Phase::MapChoice);
            p.apply_public_action(a,None).unwrap();
        }
        assert!(p.opening && p.rm.phase()==Phase::Combat);
        assert_eq!(p.rm.run_state.master_deck,deck);
        let s=p.rm.combat.as_ref().unwrap();let link=s.deck_link.unwrap();
        assert_eq!(link.len as usize,deck.len());
        for i in 0..deck.len(){
            let u=link.uid_of(i).unwrap();
            assert_eq!(link.deck_index_of(u),Some(i));assert_eq!(s.cards[u.get() as usize-1].uid,u);
        }
        assert!(s.cards.iter().enumerate().all(|(j,c)|c.uid.get()==j as u32+1));
        let note=cd_json!({"before":before,"effective":effective,"move":format!("{a:?}"),"cursor":cursor,
            "first":link.first_uid,"len":link.len,"next":s.cards.len()+1,"after":s.run_rng.combat_counter_fingerprint()});
        INFO.with(|v|*v.borrow_mut()=note);
        READY.with(|v|*v.borrow_mut()=Some((q.clone(),p.clone())));
        p
    }
    fn reset_tap(){/* CD2_RESET */}
    pub fn cd_fields(&self)->CdValue{
        let run=&self.rm.run_state;
        cd_json!({"act":run.act_index,"floor":run.total_floor,"enc":self.encounter(),"trace":INFO.with(|v|v.borrow().clone()),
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
