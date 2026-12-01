// One extra action-bag token per known quantity. Absent tokens represent unknowns.
// Only the immutable public view is available here.
use super::*;
const FIRST: u16 = 13995;
pub fn add(p:&mut Packed, v:View) -> [usize;11] {
    let n=p.groups.len();
    let start=p.ends[n-1] as usize;
    let ids=p.ids.split_off(start);
    let weights=p.weights.split_off(start);
    let ends=p.ends.split_off(n);
    let mut prev=0;
    let mut counts=[0;11];
    for (i,end) in ends.into_iter().enumerate(){
        let end=end as usize-start;
        p.ids.extend_from_slice(&ids[prev..end]);
        p.weights.extend_from_slice(&weights[prev..end]);
        prev=end;
        let action=v.menu[p.actions[i][2] as usize];
        let mut known=|k:usize,x:i32| {
            counts[k]+=1;
            p.ids.push(FIRST+k as u16);
            p.weights.push(1.+x.max(0) as f32/16.);
        };
        if let Some(b)=v.combat {
            let incoming:i32=b.enemies.iter().filter(|e|e.hp>0)
                .filter_map(|e|e.attack).map(|(d,h)|d.max(0)*i32::from(h)).sum();
            let plain=b.powers.iter().all(|(s,_)|matches!(s.as_str(),"Strength"|"Dexterity"|"Weak"|"Frail"|"Vulnerable")) &&
                b.relics.iter().all(|(s,_)|matches!(s.as_str(),"BurningBlood"|"LeadPaperweight"|"LostCoffer"|"ScrollBoxes"|"FishingRod"|"PhialHolster"|"Anchor"|"Vajra"|"OddlySmoothStone"));
            let power=|k:&str|b.powers.iter().find(|(s,_)|s==k).map_or(0,|p|p.1);
            if let EndTurn=action {known(1,(incoming-b.block).max(0));}
            if let PlayCard{hand_idx,target}=action {
                let c=&b.hand[hand_idx];
                if c.cost>=0 {known(0,c.cost);}
                let clean=plain && c.replay==0 && c.enchantments.is_empty() && c.affliction=="None";
                if clean && c.kind=="DefendIronclad" {
                    let base=(c.block+power("Dexterity")).max(0);
                    let block=if power("Frail")>0 {base*3/4}else{base};
                    known(2,block);
                    known(3,(incoming-b.block-block).max(0));
                }
                if clean && c.kind=="StrikeIronclad" {
                    if let Some(e)=target.and_then(|j|b.enemies.get(j as usize)){
                        if e.hp>0 && e.powers.iter().all(|(s,_)|matches!(s.as_str(),"Weak"|"Frail"|"Vulnerable"|"Strength"|"Thorns")) {
                            let base=(c.damage+power("Strength")).max(0);
                            let vulnerable=e.powers.iter().any(|(s,n)|s=="Vulnerable" && *n>0);
                            let modified=base*(if vulnerable{3}else{2})*(if power("Weak")>0{3}else{4})/8;
                            let damage=(modified-e.block).clamp(0,e.hp);
                            known(4,damage);
                            known(5,i32::from(e.hp>0 && damage==e.hp));
                            let thorns=e.powers.iter().find(|(s,_)|s=="Thorns").map_or(0,|p|p.1);
                            known(8,thorns);
                            let potential:i32=b.hand.iter().filter(|c|c.kind=="StrikeIronclad" && c.enchantments.is_empty() && c.affliction=="None" && c.replay==0)
                                .map(|c|(c.damage+power("Strength")).max(0)*(if vulnerable{3}else{2})*(if power("Weak")>0{3}else{4})/8).sum();
                            known(9,potential);
                        }
                    }
                }
                if clean && matches!(c.kind.as_str(),"StrikeIronclad"|"DefendIronclad") && c.cost>=0 {
                    known(10,(b.energy-c.cost).max(0));
                }
            }
        }else if let UsePotionOutOfCombat{potion_slot}=action {
            if let Some(i)=v.run.potion_slots.iter().position(|s|*s as usize==potion_slot) {
                let percent=match v.run.potions[i].as_str(){"BloodPotion"=>20,"Ambergris"=>50,_=>0};
                if percent>0 {known(6,(maxhp(v)*percent/100).min((maxhp(v)-hp(v)).max(0)));}
            }
        }
        if let TakeReward{idx}=action {
            if let Some(q)=v.run.rewards.iter().find(|r|r.0==idx)
                .and_then(|r|r.1.strip_prefix("Gold/")).and_then(|x|x.parse::<i32>().ok()){
                known(7,q);
            }
        }
        p.ends.push(p.ids.len() as u32);
    }
    counts
}

