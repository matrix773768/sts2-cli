"""Stage selected frozen unit-test bodies against the release libraries."""
from pathlib import Path
import re
import textwrap
import sys

root, dest = map(Path, sys.argv[1:3])
extension = Path(sys.argv[3]) if len(sys.argv)>3 else None
groups = [
    ("cards", "crates/sts2-content/src/cards/ironclad/tests.rs", """
use sts2_core::{*, cards::*, card_effects::dispatch};
use sts2_content::cards::dispatch::ensure_installed as install_pool;
use smallvec::SmallVec;
use std::num::NonZeroU32;
""", "fresh_state_with_enemy push_play_card push_draw_card push_hand_card",
     "perfected_strike_counts_pile_strikes_not_orphans body_slam_damage_equals_block burning_pact_exhausts_selected_card_then_draws feed_overkill_grants_three_max_hp rampage_scales_via_combat_vars pommel_strike_draws_one headbutt_single_discard_auto_takes_no_choice armaments_single_upgradable_auto_upgrades_no_choice armaments_opens_upgrade_choice_and_upgrades_selection whirlwind_consumes_all_energy_hits_all_enemies true_grit_unupgraded_exhausts_random_and_advances_rng true_grit_upgraded_opens_exhaust_choice_without_advancing_rng"),
    ("relics", "crates/sts2-core/src/relic_effects/tests.rs", """
use sts2_core::{*, relic_effects::*, cards::*};
use std::num::NonZeroU32;
""", "fresh_state_with_player give_player_relic kunai_counter set_kunai_counter player_power_amount push_card make_card_ctx",
     "kunai_third_attack_grants_dexterity kunai_no_dex_on_first_two_attacks kunai_skill_and_power_do_not_increment kunai_before_side_turn_start_resets_counter kunai_after_combat_end_resets_counter burning_blood_heals_six_after_combat_victory burning_blood_does_not_fire_without_relic burning_blood_caps_at_max_hp")
]
groups.append(("powers","crates/sts2-core/src/hooks.rs",
    "use sts2_core::{*, hooks::*}; use std::num::NonZeroU32;",
    "state_with_player_power power_uid",
    "corruption_zeroes_skill_cost feel_no_pain_grants_block_on_exhaust dark_embrace_draws_on_exhaust"))
if extension:
    module,path,imports,helpers,cases=groups[0]
    groups[0]=(module,path,imports,helpers,cases+" headbutt_moves_discard_card_to_top_of_draw")
code = ["#![allow(unused_imports,dead_code)]"]
if extension:
    code.append("mod online;")
tests = []
for module, path, imports, helpers, cases in groups:
    source = (root / path).read_text(encoding="utf8")
    code += ["mod " + module + " {", imports]
    for name in (helpers + " " + cases).split():
        indent = "    " if module == "powers" else ""
        body = textwrap.dedent(re.search("^"+indent+"fn "+name+r"\(.*?^"+indent+r"\}",source,re.M|re.S)[0])
        if module=="powers":
            body=body.replace("CombatState::default()", "CombatState { game_version: GameVersion::V0_113_0, ..Default::default() }")
        body = body.replace("crate::", "sts2_core::")
        if name == "fresh_state_with_enemy":
            body = body.replace("rng: sts2_core", "game_version: GameVersion::V0_113_0,\n        rng: sts2_core")
        if name == "fresh_state_with_player":
            body = body.replace("let mut state = CombatState::default();", "let mut state = CombatState { game_version: GameVersion::V0_113_0, ..Default::default() };")
        code.append("pub " + body)
    if module=="cards":
        extra=Path(__file__).with_name("extra.inc").read_text(encoding="utf8")
        if extension:
            extra += "\n" + extension.read_text(encoding="utf8")
        code.append(extra)
        tests.extend("cards::"+n for n in re.findall(r"pub fn (\w+)\(", extra))
    tests += [module + "::" + c for c in cases.split()]
    code.append("}")
code += ["fn main() { sts2_content::cards::dispatch::ensure_installed(); let mut passed = Vec::new();"]
for test in tests:
    code += [f'{test}(); passed.push("{test}");']
code += ['let out=std::path::PathBuf::from(std::env::args().nth(2).unwrap());',
         'std::fs::write(out.join("verification.json"),serde_json::to_vec_pretty(&passed).unwrap()).unwrap();}']
dest.write_text("\n".join(code), encoding="utf8")
