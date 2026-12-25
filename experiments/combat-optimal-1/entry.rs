impl Environment{
    pub fn optimal(seed:u32)->Self{
        use sts2_core::runstate::{RoomType,Room};
        use sts2_content::encounters::{find,encounter_index};
        const N:[&str;8]=["FUZZY_WURM_CRAWLER_WEAK","NIBBITS_WEAK","SEAPUNK_WEAK","SHRINKER_BEETLE_WEAK","SLUDGE_SPINNER_WEAK","TOADPOLES_WEAK","CORPSE_SLUGS_WEAK","SLIMES_WEAK"];
        let name=N[(seed%8)as usize];
        let mut rm=crate::setup::new_run(seed);
        let r=&mut rm.run_state;
        assert_eq!(r.ascension_level,10);
        assert_eq!(r.game_version,VER);
        let room=RoomType::Monster;
        r.total_floor=0;r.act_index=1;r.current_room=Some(Room::new(room));r.in_ancient_room=false;
        r.current_encounter_idx=Some(encounter_index(find(name).unwrap()));
        let combat=sts2_content::run_callbacks::enter_combat_for_encounter(r,name,room).unwrap();
        r.total_floor=1;r.act_floor=1;
        rm.debug_enter_combat(combat,room);
        Self{rm,opening:false,history:vec![],revision:identity()}
    }
}
