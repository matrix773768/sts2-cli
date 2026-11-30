use sts2_content::run_callbacks::{
    initialize_run_setup, new_run_manager_for_character_with_ascension,
};
use sts2_core::{potions::CharacterId, run_manager::RunManager, GameVersion};

pub(crate) fn new_run(seed: u32) -> RunManager {
    sts2_content::relics::dispatch::ensure_installed();
    sts2_core::relic_effects::ensure_installed();
    sts2_content::potions::dispatch::ensure_installed();
    let version = GameVersion::V0_113_0;
    let master = version.run_seed_hash(&sts2_core::canonicalize_seed(&format!("INFRA3A{seed}")));
    let mut rm = new_run_manager_for_character_with_ascension(
        master as i32,
        CharacterId::Ironclad, 10,
    ).with_game_version(version).with_run_seed(master)
    .with_neow_start();
    let rs = &mut rm.run_state;
    rs.reward_screen = true;
    rs.deck_select_screens = true;
    rs.interactive_potion_swap = true;
    rs.ooc_potion_actions = true;
    rs.set_agent_decisions();
    rs.offer_lethal_event_options = true;
    rm = rm.with_rolled_act1();
    initialize_run_setup(&mut rm);
    rm
}
