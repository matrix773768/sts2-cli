use serde_json::{json, Value};
use std::collections::BTreeMap;
use sts2_content::{encounters::{find,EncounterTier},run_callbacks::{enter_combat_for_encounter,new_run_manager_for_character_from_string_seed_for}};
use sts2_core::{ActVariant,GameVersion,monster_ai::{ConditionFn,MonsterState},potions::CharacterId,runstate::RoomType};

fn graph(ai: &sts2_core::MonsterAi) -> Value {
    let mut nodes=BTreeMap::new();
    for (id,state) in ai.states.iter() {
        let node=match state {
            MonsterState::Move(m)=>json!({"type":"move","intents":m.intents.iter().map(|i|format!("{i:?}")).collect::<Vec<_>>(),
                "next":m.follow_up,"once":m.must_perform_once}),
            MonsterState::RandomBranch(r)=>json!({"type":"random","branches":r.branches.iter().map(|b|
                json!({"to":b.state_id,"repeat":format!("{:?}",b.repeat_type),"max":b.max_times,"weight":b.weight,"cooldown":b.cooldown})).collect::<Vec<_>>()}),
            MonsterState::ConditionalBranch(r)=>json!({"type":"condition","branches":r.branches.iter().map(|b|
                json!({"to":b.state_id,"predicate":match b.condition {ConditionFn::Stateless(_)=>"global",ConditionFn::OwnerAware(_)=>"owner",ConditionFn::CounterAware(_)=>"counter"}})).collect::<Vec<_>>()}),
        };
        nodes.insert(*id,node);
    }
    json!(nodes)
}
fn main() {
    sts2_content::relics::dispatch::ensure_installed();
    sts2_core::relic_effects::ensure_installed();
    sts2_content::potions::dispatch::ensure_installed();
    let args: Vec<_>=std::env::args().collect();
    let encounter=&args[1]; let variant=&args[2]; let n:usize=args[3].parse().unwrap();
    let enc=find(encounter).unwrap();
    let mut tables:Vec<Value>=vec![];let mut worlds=vec![];
    for i in 0..n {
        let seed=format!("D11SPAWN{encounter}{i}");
        let mut rm=new_run_manager_for_character_from_string_seed_for(GameVersion::V0_113_0,&seed,CharacterId::Ironclad);
        let rs=&mut rm.run_state;
        rs.act_index=match variant.as_str() {"HIVE"=>2,"GLORY"=>3,_=>1};
        rs.act1=if variant=="UNDERDOCKS"{ActVariant::Underdocks}else{ActVariant::Overgrowth};
        rs.total_floor=16*(rs.act_index as i32-1)+8;
        rs.relics.clear();rs.relic_counters.clear();rs.potions.clear();rs.potion_slot_indices.clear();
        let room=match enc.tier{EncounterTier::Elite=>RoomType::Elite,EncounterTier::Boss=>RoomType::Boss,_=>RoomType::Monster};
        let st=enter_combat_for_encounter(rs,encounter,room).unwrap();let mut lineup=vec![];
        for uid in &st.enemy_uids {
            let c=st.creatures.iter().find(|c|c.id.get()==uid.get()).unwrap();
            let ai=c.ai.as_ref().unwrap();
            let table=graph(ai);let index=tables.iter().position(|x|*x==table).unwrap_or_else(||{tables.push(table);tables.len()-1});
            let powers=c.powers.iter().filter_map(|u|st.powers.get_by_id(u.0)).map(|p|(format!("{:?}",p.kind),p.amount)).collect::<Vec<_>>();
            lineup.push(json!({"species":c.monster_id.0,"hp":c.current_hp,"block":c.block,"powers":powers,"graph":index,
                "initial":ai.initial,"opening":ai.current_state_id(),"counter":ai.counter()}));
        }
        worlds.push(lineup);
    }
    println!("{}",json!({"graphs":tables,"worlds":worlds}));
}
