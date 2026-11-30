pub fn public_test_card(
    env: &environment::Environment,
    index: usize,
    up: bool,
) -> public::CardFact {
    use sts2_core::cards::CardId::*;
    let ids = [
        Bloodletting,
        Impervious,
        ShrugItOff,
        Headbutt,
        StrikeIronclad,
        DefendIronclad,
        BodySlam,
        BurningPact,
        DarkEmbraceCard,
        FeelNoPainCard,
    ];
    let st = env.rm.combat.as_ref().unwrap();
    let c = sts2_content::cards::v0111::card_pod_for(ids[index], up, st.game_version).unwrap();
    public::CardFact::new(&c, i32::from(c.cost.base()))
}
