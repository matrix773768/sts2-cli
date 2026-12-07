"""Isolated v0.114 single-player Plating timing overlay, pinned to the audited Rust source."""


def correct_player_timing(source):
    early = """            // Player-owned Plating (NeutronAegis) and Colossus tick normally.
            let enemy_plating = power.kind == PowerKind::Plating"""
    deferred = """            // In v0.114 single player, Plating is still intact at C.
            // The original decrements it at AfterSideTurnStart after turn one.
            if power.kind == PowerKind::Plating
                && state.game_version == crate::GameVersion::V0_114_0
                && !state.coop.full
                && owner_of_listener(state, listener) == Some(CreatureRef::Player)
            {
                return None;
            }
            let enemy_plating = power.kind == PowerKind::Plating"""
    old_start = """            // starts after turn 1. Rust ticks it at the enemy turn END
            // instead (`on_turn_end_enemy_side`), which a PaelsEye extra turn
            // skips: no enemy turn runs before it, yet C# still ticks at its
            // start (act23 Necrobinder:1006). Tick here for exactly that turn;
            // the next enemy turn end covers the following one as usual.
            if ctx.side != Side::Player || !state.combat_log.taking_extra_turn {
                return None;
            }"""
    new_start = """            // starts after turn 1. Keep the legacy scheduling outside the
            // isolated v0.114 single-player scope, including its extra turn.
            let deferred_at_c = state.game_version == crate::GameVersion::V0_114_0 && !state.coop.full;
            let should_tick = if deferred_at_c {
                state.turn_number() > 1
            } else {
                state.combat_log.taking_extra_turn
            };
            if ctx.side != Side::Player || !should_tick {
                return None;
            }"""
    if source.count(early) != 1 or source.count(old_start) != 1:
        raise ValueError("Unexpected baseline Plating hook source")
    return source.replace(early, deferred).replace(old_start, new_start)
