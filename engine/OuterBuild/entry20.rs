use crate::{entity_input::{Driver, Frame}, environment::Environment};
use serde_json::{json, Value};
use sts2_content::encounters::{act1_encounters, EncounterTier};
use sts2_core::{GameVersion, potions::CharacterId, run_rng_set::RunRngSet,
    runstate::{Room, RoomType}};

fn public_frame(frame: &Frame) -> Value {
    let v = frame.view();
    json!({"run":v.run,"board":v.combat,"legal":v.menu.iter().map(|x|format!("{x:?}")).collect::<Vec<_>>(),
        "mask":v.masked,"map":v.map})
}

pub fn inventory(env: &Environment, frame: &Frame) -> Value {
    let rs = &env.rm.run_state;
    let v = frame.view();
    let card_instances: Vec<_> = rs.master_deck.iter().map(|c|format!("{:?}",c.uid)).collect();
    let counters: Vec<_> = rs.relics.iter()
        .map(|id| (format!("{id:?}"), rs.relic_counters.get(id).copied(), rs.owns_active_relic(*id)))
        .collect();
    json!({"deck":v.run.deck,"instances":card_instances,"relics":v.run.relics,"native_counters":counters,
        "potions":v.run.potions,"potion_slots":v.run.potion_slots,"belt":v.run.belt_capacity,
        "hp":v.run.hp,"max":v.run.max_hp,"gold":v.run.gold,"act":v.run.act,"floor":v.run.floor,
        "monster_visits":rs.monster_combats_this_act,"elite_visits":rs.elite_combats_this_act,
        "region":format!("{:?}",rs.act1),"boss":env.visible_boss(),"ascension":rs.ascension_level})
}

fn replay(mut driver: Driver, tape: &[Value]) -> Result<(Driver,Frame), &'static str> {
    let mut frame = driver.observe();
    for action in tape {
        let native = action.as_u64().ok_or("native_index")? as usize;
        let local = (0..frame.view().menu.len()).find(|&i|frame.native_index(i)==Some(native))
            .ok_or("masked_or_absent_action")?;
        frame=driver.step(&frame,local).map_err(|_|"native_step_failed")?;
    }
    Ok((driver,frame))
}

pub fn inspect(driver: Driver, tape: &[Value]) -> Result<Value, &'static str> {
    let (driver,frame)=replay(driver,tape)?;
    let env=driver.environment();
    let rs=&env.rm.run_state;
    if frame.view().combat.is_some() || env.outcome().is_some() || rs.act_index!=1 {
        return Err("outside_act1_required");
    }
    let mut weak=vec![];
    let mut normal=vec![];
    let mut elite=vec![];
    for enc in act1_encounters(rs.act1) {
        match enc.tier {
            EncounterTier::Weak => weak.push(enc.id),
            EncounterTier::Normal => normal.push(enc.id),
            EncounterTier::Elite => elite.push(enc.id),
            _ => (),
        }
    }
    Ok(json!({"source":inventory(env,&frame),"public":public_frame(&frame),
        "pool":{"weak":weak,"normal":normal,"elite":elite,"boss":env.visible_boss()}}))
}

pub fn prepare(driver: Driver, q: &Value, prefix: &[Value])
    -> Result<(Driver,Frame,Value), &'static str> {
    let (driver,frame)=replay(driver,q["prefix"].as_array().ok_or("source_prefix")?)?;
    let original=driver.environment();
    let mut env=original.clone();
    let rs = &mut env.rm.run_state;
    if frame.view().combat.is_some() || original.outcome().is_some() || rs.act_index!=1 ||
        rs.game_version!=GameVersion::V0_113_0 || rs.character_id!=CharacterId::Ironclad ||
        rs.ascension_level!=10 || rs.event_combat.is_some() {
        return Err("unsupported_source_context");
    }
    let enc_id=q["enc"].as_str().ok_or("missing_encounter")?;
    let enc=act1_encounters(rs.act1).iter().find(|e|e.id==enc_id).ok_or("outside_region_pool")?;
    let start_hp=match q["hp"].as_str() {
        Some("actual") => rs.current_hp,
        Some("full") => rs.max_hp,
        _ => i32::try_from(q["hp"].as_i64().ok_or("entry_hp")?).map_err(|_|"entry_hp")?,
    };
    if start_hp<=0 || start_hp>rs.max_hp { return Err("entry_hp_out_of_range"); }
    let key=q["key"].as_u64().ok_or("battle_key")?;
    let gen=rs.generated_rooms.first_mut().ok_or("missing_act_context")?;
    let generated=gen.clone();
    let room=match enc.tier {
        EncounterTier::Weak | EncounterTier::Normal => {
            if (enc.tier==EncounterTier::Weak)!=(rs.monster_combats_this_act<3) {
                return Err("wrong_ordinary_tier_for_context");
            }
            if gen.normal_encounters.is_empty() {return Err("empty_ordinary_pool");}
            let i=rs.monster_combats_this_act as usize % gen.normal_encounters.len();
            gen.normal_encounters[i]=enc.id;
            RoomType::Monster
        }
        EncounterTier::Elite => {
            if gen.elite_encounters.is_empty() {return Err("empty_elite_pool");}
            let i=rs.elite_combats_this_act as usize % gen.elite_encounters.len();
            gen.elite_encounters[i]=enc.id;
            RoomType::Elite
        }
        EncounterTier::Boss => {
            if enc.id!=gen.boss_id {return Err("boss_not_public_map_boss");}
            RoomType::Boss
        }
        _ => return Err("unsupported_tier"),
    };
    // Condition the pre-initialization run on HP and a fresh native stream set.
    // The placement is a combat-only context, without map traversal or rewards.
    rs.current_hp=start_hp;
    rs.rng=RunRngSet::new_for(rs.game_version,key);
    rs.current_room=Some(Room::new(room));
    rs.in_ancient_room=false;
    let original_deck=rs.master_deck.clone();
    let builder=sts2_content::run_callbacks::ironclad_content_callbacks().build_combat_for_room
        .ok_or("missing_native_initializer")?;
    let combat=builder(rs,1,room).ok_or("unsupported_native_initializer")?;
    rs.generated_rooms[0]=generated;
    if rs.master_deck!=original_deck {return Err("initializer_changed_permanent_deck");}
    if combat.is_over {return Err("settled_during_initialization");}
    env.rm.debug_enter_combat(combat,room);
    if env.encounter().map(|e|e.0)!=Some(enc.id) {return Err("wrong_native_encounter");}
    let mut driver=Driver::from_environment(env);
    let start=driver.observe();
    let root=json!({"entry_hp":start_hp,"source":inventory(original,&frame),"entered":inventory(driver.environment(),&start),
        "initial":public_frame(&start),"encounter":enc.id,"room":driver.environment().encounter().unwrap().1});
    let (driver,frame)=replay(driver,prefix)?;
    Ok((driver,frame,root))
}
