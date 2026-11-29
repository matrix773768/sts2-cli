"""Patch two reviewed finite choice sites in the pinned core and content."""
from pathlib import Path


def replace_once(path, before, after):
    text = path.read_text(encoding="utf8")
    if text.count(before) != 1:
        raise ValueError(f"Expected one patch site in {path}")
    path.write_text(text.replace(before, after), encoding="utf8")


def install(build):
    here = Path(__file__).parent
    lib = build / "crates/sts2-core/src/lib.rs"
    anchor = "        let idx = self\n            .run_rng\n            .combat_targets"
    replace_once(lib, anchor, """        if let Some(i) = engine_chance::select(engine_chance::Kind::AliveTarget, alive.len()) {
            return Some(alive[i]);
        }
""" + anchor)
    with lib.open("a", encoding="utf8") as out:
        out.write("\n" + (here / "chance.rs.inc").read_text(encoding="utf8"))
    specs = build / "crates/sts2-content/src/cards/ironclad/specs.rs"
    anchor = "    state\n        .run_rng\n        .combat_card_generation\n        .shuffle_for(state.game_version, &mut pool);"
    replace_once(specs, anchor, """    if let Some(i) = sts2_core::engine_chance::select(sts2_core::engine_chance::Kind::GeneratedAttack, pool.len()) {
        return Some(pool[i]);
    }
""" + anchor)
