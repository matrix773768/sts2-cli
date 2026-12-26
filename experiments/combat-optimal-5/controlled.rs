impl Environment {
    pub fn controlled(seed:u32,q:&CdValue)->Self{
        use sts2_core::runstate::{RoomType,Room};
        use sts2_content::encounters::{find,encounter_index};
        use sts2_content::cards::pool_order::{Pool,generate_all_cards};
        use sts2_core::potions::CharacterId;
        let mut rm=crate::setup::new_run(seed/2048);
        let r=&mut rm.run_state;
        assert_eq!(r.ascension_level,10);
        let name=q["enc"].as_str().unwrap();
        let pool=generate_all_cards(Pool::Character(CharacterId::Ironclad),VER);
        if let Some(xs)=q["remove"].as_array(){
            for k in xs{
                let j=k.as_u64().unwrap()as usize;
                assert!(r.removal_offer_order().contains(&j));r.master_deck.remove(j);
            }
        }
        for item in q["add"].as_array().unwrap(){
            let id=*pool.iter().find(|id|format!("{id:?}")==item[0].as_str().unwrap()).unwrap();
            let c=sts2_core::build_card_for_version(id,item[1]==1,VER).unwrap();
            r.add_card_to_deck_with_hooks(c,sts2_core::relic_effects::AddSource::Other);
        }
        if let Some(xs)=q["upgrade"].as_array(){
            for k in xs{
                let j=k.as_u64().unwrap()as usize;
                let id=r.master_deck[j].card_id;
                r.master_deck[j]=sts2_core::build_card_for_version(id,true,VER).unwrap();
            }
        }
        let room=if q["elite"]==true{RoomType::Elite}else{RoomType::Monster};
        r.total_floor=0;r.act_index=1;r.current_room=Some(Room::new(room));r.in_ancient_room=false;
        r.current_encounter_idx=Some(encounter_index(find(name).unwrap()));
        let combat=sts2_content::run_callbacks::enter_combat_for_encounter(r,name,room).unwrap();
        r.total_floor=1;r.act_floor=1;
        rm.debug_enter_combat(combat,room);
        Self{rm,opening:false,history:vec![],revision:identity()}
    }
}
