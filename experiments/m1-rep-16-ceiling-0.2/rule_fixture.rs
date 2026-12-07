//! Exercise the actual native card-play and damage implementation on the same isolated fixture facts.
use serde_json::{json,Value};
use sts2_core::{Action, CardUid, CombatPhase, CombatState, GameVersion, MonsterKind, Power, PowerKind, PowerUid};
use sts2_core::cards::CardId;

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let job: Value = serde_json::from_str(&args[1]).unwrap();
    let card = if job["rule"]=="shinies" {CardId::MyShinies} else {CardId::StrikeIronclad};
    let upgraded = job["upgrade"].as_u64().unwrap()==1;
    sts2_content::cards::dispatch::ensure_installed();
    for game in [GameVersion::V0_113_0,GameVersion::V0_114_0] {
        let mut s = CombatState {game_version:game, phase:CombatPhase::PlayerPlayPhase, round:1, ..Default::default()};
        s.player.character = Some(sts2_core::potions::CharacterId::Ironclad);
        s.player.current_hp = 64;
        s.player.max_hp = 80;
        s.player.energy = 3;
        s.gold = job["gold"].as_i64().unwrap() as i32;
        s.init_player_creature();
        s.spawn_enemy(MonsterKind::ShrinkerBeetle);
        let target=s.enemy_uids[0];
        let foe=s.creatures.iter_mut().find(|x|x.id==target.0).unwrap();
        foe.current_hp=job["hp"].as_i64().unwrap() as i32;
        foe.max_hp=foe.current_hp;
        foe.block=job["block"].as_i64().unwrap() as i32;
        let before=(foe.current_hp,foe.block);
        if card==CardId::StrikeIronclad {
            let uid=PowerUid::new(1).unwrap();
            foe.powers.push(uid);
            s.powers.push(Power{id:uid.0,kind:PowerKind::HardToKill,amount:2,counter:0,applier:None,skip_next_tick:false});
        }
        let uid=CardUid::new(1).unwrap();
        let mut c=sts2_content::cards::v0111::card_pod_for(card,upgraded,game).unwrap();
        let damage=c.base_damage;
        c.uid=uid;
        s.cards.push(c);
        s.player.hand.push(uid);
        let result=sts2_core::apply(&mut s,Action::PlayCard{hand_index:0,target:Some(0)});
        let foe=s.creatures.iter().find(|x|x.id==target.0).unwrap();
        println!("{}",json!({"game":game,"result":format!("{result:?}"),"base_damage":damage,
                             "hp_loss":before.0-foe.current_hp,"block_loss":before.1-foe.block}));
    }
}
