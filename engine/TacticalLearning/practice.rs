/// Synthetic auxiliary starts use ordinary native card instances, hand capacity and energy.
pub fn practice_build(env:&mut crate::environment::Environment,variant:u64,seed:u64) {
    use sts2_core::{cards::CardId::*,card_effects::PileKind};
    let s=env.rm.combat.as_mut().unwrap();
    sts2_core::blindfold::blindfold_root(s,seed);
    for id in [BodySlam,Impervious,DefendIronclad] {
        if s.player.hand.len()>=10 {break}
        let upgraded=id==BodySlam || (variant/3)%2==1;
        let card=sts2_content::cards::v0111::card_pod_for(id,upgraded,s.game_version).unwrap();
        sts2_core::card_effects::spawn_card_into_pile(s,card,PileKind::Hand);
    }
}
