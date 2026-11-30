// Probe only. Create a small training grid in the first real combat.
pub fn rep3_fixture(
    env: &mut environment::Environment,
    card: usize,
    power: usize,
    variant: usize,
) -> (i32, bool) {
    use sts2_core::{cards::CardId::*, Power, PowerKind, PowerUid};
    let ids = [
        Impervious,
        Offering,
        Feed,
        Shockwave,
        StrikeIronclad,
        ShrugItOff,
        Bash,
        BodySlam,
    ];
    let kinds = [
        PowerKind::FeelNoPain,
        PowerKind::DarkEmbrace,
        PowerKind::Strength,
        PowerKind::Dexterity,
    ];
    let st = env.rm.combat.as_mut().unwrap();
    let uid = st.player.hand[0];
    st.player.hand.truncate(1);
    let mut c =
        sts2_content::cards::v0111::card_pod_for(ids[card], variant % 2 == 1, st.game_version)
            .unwrap();
    c.uid = uid;
    st.cards[uid.0.get() as usize - 1] = c;
    st.player.energy = 6;
    st.player.block = [0, 3, 9, 15][variant % 4];
    assert!(
        st.player_power_amount(PowerKind::FeelNoPain) == 0
            && st.player_power_amount(PowerKind::DarkEmbrace) == 0
    );
    let id = PowerUid::new(1000).unwrap();
    st.powers.push(Power {
        id: id.0,
        kind: kinds[power],
        amount: 1 + (variant / 2) as i32,
        counter: 0,
        applier: None,
        skip_next_tick: false,
    });
    st.player.powers.push(id);
    let listener = st.player_power_amount(PowerKind::FeelNoPain) > 0
        || st.player_power_amount(PowerKind::DarkEmbrace) > 0;
    (
        sts2_core::hooks::effective_card_cost(st, uid),
        sts2_core::card_effects::card_exhausts_inst(&c) && listener,
    )
}
