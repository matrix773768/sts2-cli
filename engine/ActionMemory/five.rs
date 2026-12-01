// Offline fixture only. Reuse the ten-card hand and discarded Body Slam
// from CrossZone/witness.rs, then let the original combat engine execute it.
pub fn rep6_five(env:&mut crate::environment::Environment) {
    use sts2_core::{cards::CardId::*,card_effects::PileKind};
    let s=env.rm.combat.as_mut().unwrap();
    s.player.hand.clear();s.player.draw.clear();s.player.discard.clear();
    s.player.exhaust.clear();s.player.play.clear();s.player.pinned_top.clear();s.player.pinned_bottom.clear();
    s.player.energy=3;s.player.block=2;s.player.powers.clear();
    for id in [Bloodletting,Impervious,ShrugItOff,Headbutt,StrikeIronclad,StrikeIronclad,StrikeIronclad,
            DefendIronclad,DefendIronclad,DefendIronclad,BodySlam] {
        let card=sts2_content::cards::v0111::card_pod_for(id,false,s.game_version).unwrap();
        let pile=if id==BodySlam {PileKind::Discard}else{PileKind::Hand};
        sts2_core::card_effects::spawn_card_into_pile(s,card,pile);
    }
}
