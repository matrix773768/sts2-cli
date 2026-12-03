// Replay audit only. This table is never passed to Family or Value.
fn screen(v:View)->Value {
    let r=v.run;
    let legal:Vec<_>=v.menu.iter().enumerate().filter(|(i,_)|Some(*i)!=v.masked)
        .map(|(i,a)|json!([i,format!("{a:?}"),v.targets.get(i)])).collect();
    json!({"phase":r.phase,"route":r.route,"legal":legal,
        "combat":v.combat,"selected":r.deck_selected,
        "offers":{"cards":r.card_reward,"bundles":r.card_reward_bundles,"enchant":r.card_reward_enchants,
        "rewards":r.rewards,"event":r.event,"options":r.options,"rest":r.rest_options,
        "shop":if r.phase=="Shop"{r.shop.as_ref()}else{None},"boss_relics":r.boss_relics,
        "grant":v.offers.grant,"grant_bounds":v.offers.grant_bounds,"chest":v.offers.chest,
        "relic":v.offers.relic,"swap":v.offers.swap,"map_moves":v.offers.map_moves,
        "choice_positions":v.offers.choice_positions,"deck_bounds":v.offers.deck_bounds,"extra_picks":v.offers.extra_picks}})
}
fn screen_id(table:&mut Vec<Value>,v:View)->usize{
    let value=screen(v);
    if let Some(i)=table.iter().position(|s|s==&value){return i;}
    table.push(value);table.len()-1
}
