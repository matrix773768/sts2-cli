
// Research-only first battle constraints. Never change the physical environment,
// legal actions, masked slots, chained handoff or SF8 acceptance. All masks
// derive from the public combat board. Prefix forcing takes precedence.
fn rp5_forbid(v:View, i:usize, mode:u8)->bool {
    if mode==0 {return false;}
    let slot=match v.menu[i] {
        DrinkPotion{potion_slot,..}|DiscardPotion{potion_slot}=>potion_slot,
        _=>return false,
    };
    if mode==2 {return true;}
    let b=v.combat.unwrap();
    let danger=b.enemies.iter().filter_map(|x|x.attack)
        .map(|(a,n)|i64::from(a.max(0))*i64::from(n)).sum::<i64>();
    if b.hp*5<=b.max_hp*2 || i64::from(b.hp+b.block)<=danger {return false;}
    // Combat actions index the compact bottle vector. slot_indices is display order.
    // Saving the last portable potion is distinct from saving a free Rock.
    let kind=&b.potions[slot];
    kind!="PotionShapedRock" && (kind=="FairyInABottle" ||
        b.potions.iter().filter(|p|p.as_str()!="PotionShapedRock" &&
                                 p.as_str()!="FairyInABottle").count()<=1)
}

fn rp5_allowed(v:View,mut order:Vec<usize>,mode:u8)->Vec<usize> {
    if mode>0 {order.retain(|&i|!rp5_forbid(v,i,mode));}
    order
}
