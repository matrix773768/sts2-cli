impl Environment{
    pub fn optimal(seed:u32)->Self{
        use sts2_core::runstate::{RoomType,Room};
        use sts2_content::encounters::{find,encounter_index};
        const N:[&str;8]=["FUZZY_WURM_CRAWLER_WEAK","NIBBITS_WEAK","SEAPUNK_WEAK","SHRINKER_BEETLE_WEAK","SLUDGE_SPINNER_WEAK","TOADPOLES_WEAK","CORPSE_SLUGS_WEAK","NIBBITS_NORMAL"];
        let name=N[(seed%8)as usize];
        let a=(seed/8%32)as usize;
        let mut rm=crate::setup::new_run(seed/512);
        let r=&mut rm.run_state;
        assert_eq!(r.ascension_level,10);
        assert_eq!(r.game_version,VER);
        use sts2_core::cards::CardId::*;
        use sts2_content::cards::pool_order::{Pool,generate_all_cards};
        assert_eq!(r.master_deck.len(),11);
        let mut edits=vec![vec![]];
        for j in 0..6{edits.push(vec![j])}
        for j in 0..6{for k in j..6{edits.push(vec![j,k])}}
        edits.extend([vec![],vec![0,0,0],vec![0,0,3],vec![1,2,4]]);
        if a==28{
            assert!(r.removal_offer_order().contains(&9));assert_eq!(r.master_deck[9].card_id,Bash);r.master_deck.remove(9);
        }
        if seed/256%2==1{edits[a].reverse()}
        for &k in &edits[a]{
            let id=[Bludgeon,IronWave,PommelStrike,ShrugItOff,Inflame,Impervious][k];
            assert!(generate_all_cards(Pool::Character(sts2_core::potions::CharacterId::Ironclad),VER).contains(&id));
            let c=sts2_core::build_card_for_version(id,false,VER).unwrap();
            r.add_card_to_deck_with_hooks(c,sts2_core::relic_effects::AddSource::Other);
        }
        let room=RoomType::Monster;
        r.total_floor=0;r.act_index=1;r.current_room=Some(Room::new(room));r.in_ancient_room=false;
        r.current_encounter_idx=Some(encounter_index(find(name).unwrap()));
        let combat=sts2_content::run_callbacks::enter_combat_for_encounter(r,name,room).unwrap();
        r.total_floor=1;r.act_floor=1;
        rm.debug_enter_combat(combat,room);
        Self{rm,opening:false,history:vec![],revision:identity()}
    }
}
