impl Environment{
    pub fn optimal(seed:u32)->Self{
        use sts2_core::runstate::{RoomType,Room};
        use sts2_content::encounters::{find,encounter_index};
        const N:[&str;22]=["CUBEX_CONSTRUCT_NORMAL", "FLYCONID_NORMAL", "FOGMOG_NORMAL", "INKLETS_NORMAL", "MAWLER_NORMAL", "RUBY_RAIDERS_NORMAL", "OVERGROWTH_CRAWLERS", "NIBBITS_NORMAL", "SLIMES_NORMAL", "SLITHERING_STRANGLER_NORMAL", "SNAPPING_JAXFRUIT_NORMAL", "VINE_SHAMBLER_NORMAL", "CORPSE_SLUGS_NORMAL", "CULTISTS_NORMAL", "FOSSIL_STALKER_NORMAL", "GREMLIN_MERC_NORMAL", "HAUNTED_SHIP_NORMAL", "LIVING_FOG_NORMAL", "PUNCH_CONSTRUCT_NORMAL", "SEAPUNK_NORMAL", "SEWER_CLAM_NORMAL", "TWO_TAILED_RATS_NORMAL"];
        let name=N[(seed%32)as usize];
        let a=(seed/32%32)as usize;
        let mut rm=crate::setup::new_run(seed/2048);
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
