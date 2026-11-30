// Only staged into the offline probe library.
pub fn rep1_fixture_board(s: &sts2_core::CombatState) -> public::Board {
    public::board(s)
}
pub fn rep1_preview_panel(env: &mut environment::Environment) {
    use sts2_core::cards::CardId::*;
    let state = env.rm.combat.as_mut().unwrap();
    state.player.block = 13;
    for (i, &uid) in state.player.hand.iter().enumerate() {
        let id = [BodySlam, PerfectedStrike, Stack, Bloodletting, ShrugItOff][i % 5];
        let mut c =
            sts2_content::cards::v0111::card_pod_for(id, i % 2 == 1, state.game_version).unwrap();
        c.uid = uid;
        state.cards[uid.0.get() as usize - 1] = c;
    }
}
