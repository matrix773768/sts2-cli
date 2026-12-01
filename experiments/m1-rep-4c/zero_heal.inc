// Additional greedy diagnostic. Return the replacement legal actor index, if any.
fn zero_heal(v:View,phys:&[usize],local:usize,logits:&[f32])->Option<usize>{
    if hp(v)!=maxhp(v){return None;}
    let act=v.menu[phys[local]];
    if let RestOption{idx}=act{
        if v.run.rest_options.len()!=2 || v.run.rest_options.get(idx)?.as_str()!="Rest" ||
            v.run.relics.iter().any(|(s,_)|matches!(s.as_str(),"StoneHumidifier"|"DreamCatcher"|"TinyMailbox")){return None;}
        let smith=v.run.rest_options.iter().position(|s|s=="Smith { enabled: true }")?;
        return phys.iter().position(|&p|v.menu[p]==RestOption{idx:smith});
    }
    // Strict subset: combat use, spare belt slot, no potion-use relic or active player power.
    let board=v.combat?;
    if !blood(v,act) || !board.powers.is_empty() || belt(v)>=v.run.belt_capacity as usize ||
        board.relics.iter().any(|(s,_)|matches!(s.as_str(),"ReptileTrinket"|"BeltBuckle")){return None;}
    (0..phys.len()).filter(|&i|!blood(v,v.menu[phys[i]]) && !matches!(v.menu[phys[i]],DiscardPotion{..}))
        .reduce(|i,j|if logits[j]>logits[i]{j}else{i})
}
