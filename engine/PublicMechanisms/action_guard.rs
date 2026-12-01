fn guard(state: &CombatState, b: &Board, m: &Move) -> bool {
    let has = |name: &str| b.relics.iter().any(|(k,_)| k == name);
    // Native discard has exactly one listener, only when removing the last potion.
    if matches!(m,Move::Discard(_)) { return b.potions.len()>1 || !has("BeltBuckle"); }
    if let Move::Core(Action::ResolveChoice{selection})=m {
        if state.enemy_side_replay.is_some(){return false;}
        if selection.len()==1 && b.choice.as_ref().is_some_and(|c| c.picked.len()+1 < usize::from(c.max)) {
            return true; // resolve_choice_action returns immediately after appending the pick.
        }
    }
    if let Move::Core(Action::DrinkPotion{potion_slot,..})=m {
        let kind=b.potions.get(usize::from(*potion_slot)).map(String::as_str);
        if state.player.request_end_turn_after_play || state.combat_log.parked_hook_choices.is_some(){return false;}
        // Nonempty hand suppresses the native empty-hand callback. A live primary
        // enemy prevents terminal/revival handling. Owned after-use listeners are excluded.
        let simple_use = !has("ReptileTrinket") && !has("BeltBuckle") && !b.hand.is_empty()
            && b.hp>0 && b.enemies.iter().any(|e|e.hp>0 && !e.powers.iter().any(|(k,_)|k=="Minion"));
        return simple_use && (kind==Some("EnergyPotion") || (legacy_context(b) &&
            matches!(kind,Some("BlockPotion"|"StrengthPotion"|"DexterityPotion"))));
    }
    if !legacy_context(b){return false}
    legacy_action(b,m)
}
