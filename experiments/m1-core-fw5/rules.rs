#[path="../setup.rs"]
mod setup;
use serde_json::json;
use sts2_content::run_callbacks::{enter_combat_for_encounter,new_run_manager_for_character_from_string_seed_for};
use sts2_core::{potions::CharacterId,runstate::RoomType,GameVersion,Intent};
fn main() {
    for seed in 81000000..81000016 {
        let v=GameVersion::V0_113_0;
        let mut high=setup::new_run(seed);
        let mut base=new_run_manager_for_character_from_string_seed_for(v,&format!("INFRA3A{seed}"),CharacterId::Ironclad);
        let mut values=vec![];
        for rm in [&mut base,&mut high] {
            let s=&mut rm.run_state;
            let c=enter_combat_for_encounter(s,"FUZZY_WURM_CRAWLER_WEAK",RoomType::Monster).unwrap();
            let e=c.creatures.iter().find(|x|x.id==c.enemy_uids[0].0).unwrap();
            let intent=e.ai.as_ref().unwrap().current_move().intents[0];
            let damage=match intent {Intent::Attack{damage}=>damage,_=>panic!("unexpected opening")};
            let gold=(0..64).map(|_|s.roll_encounter_gold(RoomType::Monster,1.).unwrap()).collect::<Vec<_>>();
            values.push(json!({"run_ascension":s.ascension_level,"combat_ascension":c.ascension,
                "enemy_hp":e.max_hp,"attack":damage,"removal_cost":sts2_core::shop::card_removal_cost(0,s.shop_ascension()),
                "gold_min":gold.iter().min(),"gold_max":gold.iter().max(),"rarity_ascension":s.card_rarity_odds.ascension_level,
                "map_ascension":s.map_ascension()}));
        }
        println!("{}",json!({"seed":seed,"a0_control":values[0],"a10":values[1]}));
        assert_eq!(values[1]["attack"],6); assert_eq!(values[0]["attack"],4);
        assert_eq!(values[1]["removal_cost"],100); assert_eq!(values[1]["rarity_ascension"],10);
        assert!(values[1]["enemy_hp"].as_i64()>values[0]["enemy_hp"].as_i64());
    }
}
