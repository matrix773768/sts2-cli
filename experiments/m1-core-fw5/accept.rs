#[path = "../setup.rs"]
mod setup;
use serde_json::json;
use sts2_core::run_manager::{Phase,RunAction};
fn main() {
    for seed in 81000000..81000016 {
        let mut rm = setup::new_run(seed);
        let s = &rm.run_state;
        let init = json!({"hp":s.current_hp,"max_hp":s.max_hp,"gold":s.gold,"belt":s.max_potion_slots,
            "cards":s.master_deck.iter().map(|c|format!("{:?}",c.card_id)).collect::<Vec<_>>(),
            "mode":format!("{:?}",s.game_mode),"version":format!("{:?}",s.game_version),
            "ascension":s.ascension_level,"double":s.has_double_boss,
            "boss_ids":[s.generated_rooms[2].boss_id,s.generated_rooms[2].second_boss_id.unwrap()],
            "elite_nodes":s.current_act_map.as_ref().unwrap().grid.values().filter(|i|format!("{:?}",s.current_act_map.as_ref().unwrap().point(**i).point_type)=="Elite").count()});
        rm.debug_park_at_act_entrance(3,32).unwrap();
        let map = rm.run_state.current_act_map.as_ref().unwrap();
        let first = map.point(map.boss.unwrap()).coord;
        let second = map.point(map.second_boss.unwrap()).coord;
        let prev=map.points_in_row(first.row-1)[0].coord;
        rm.debug_place_on_map(3,prev,vec![prev],prev.row,44).unwrap();
        let mut trace=Vec::new();
        let mut coords=Vec::new();
        let mut encounters=Vec::new();
        for _ in 0..10 {
            let phase=rm.phase();
            trace.push(format!("{phase:?}"));
            if phase==Phase::RunOver {break}
            if phase==Phase::Combat {
                let room=rm.run_state.current_room.unwrap();
                coords.push(room.map_coord.unwrap());
                encounters.push(rm.run_state.current_encounter_idx);
                rm.resolve_combat_fast(0.,true); // terminal fixture ONLY
            } else {
                let actions=rm.get_available_actions();
                let action=actions.iter().find(|a|matches!(a,RunAction::Move{..})).or(actions.first()).unwrap();
                rm.take_action(*action);
            }
        }
        println!("{}",json!({"seed":seed,"start":init,"phases":trace,"actual_nodes":coords.iter().map(|c|[c.col,c.row]).collect::<Vec<_>>(),"encounters":encounters,"won":rm.run_state.player_won,"expected_nodes":[[first.col,first.row],[second.col,second.row]]}));
        assert_eq!(coords,[first,second]);
        assert_ne!(encounters[0],encounters[1]);
        assert!(rm.run_state.player_won);
    }
}
