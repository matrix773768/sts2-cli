//! R0. Fast deterministic allocation using publicly visible resources.
//! This is an ordering hint only. Complete routes are built with the native engine.
use super::*;
pub(super) fn rank(v:View,_stage:usize,path:&[usize])->Vec<usize>{
    let b=v.combat.unwrap();
    let incoming:i32=b.enemies.iter().filter(|e|e.hp>0).filter_map(|e|e.attack).map(|(d,h)|d.max(0)*i32::from(h)).sum();
    let gap=(incoming-b.block).max(0);
    let power=|k:&str|b.powers.iter().find(|(s,_)|s==k).map_or(0,|p|p.1);
    let mut ranked:Vec<(i32,usize)>=v.menu.iter().enumerate().filter(|(i,_)|Some(*i)!=v.masked).map(|(i,x)|{
      let val=match *x {
        PlayCard{hand_idx,target}=>{
            let c=&b.hand[hand_idx];let tag=c.kind.as_str();
            let cost=c.cost.max(0);
            let enemy=target.and_then(|j|b.enemies.get(j as usize));
            let hits=match tag{"TwinStrike"|"SwordBoomerang"=>2,"Pummel"=>4,"Whirlwind"=>b.energy,_=>1};
            let mut damage=if c.damage>0 {c.damage+power("Strength")}else{0};
            if tag=="BodySlam"{damage=b.block;}
            if power("Weak")>0{damage=damage*3/4;}
            let mut kill=0;
            if let Some(e)=enemy{
                if e.powers.iter().any(|(p,n)|p=="Vulnerable"&&*n>0){damage=damage*3/2;}
                if e.hp>0&&damage*hits>=e.hp+e.block{kill=60+e.attack.map_or(0,|(x,n)|x*n as i32);}
            }
            let guard=if c.block>0{(c.block+power("Dexterity")).max(0)}else{0};
            let mech=match tag{
               "Bash"=>if b.energy>cost{9}else{4},
               "Uppercut"|"Shockwave"|"Disarm"|"FlameBarrier"=>11,
               "Offering"|"Bloodletting"=>if b.energy<=1&&b.hp>10{13}else{-7},
               "BattleTrance"|"PommelStrike"|"ShrugItOff"=>if b.energy>cost{7}else{3},
               "Inflame"|"DemonForm"|"Corruption"|"Barricade"=>14,
               "Armaments"|"Flex"|"Intimidate"=>6,
               "ParticleWall" if gap==0||path.len()>6=>-30,
               _ if c.card_type=="Power"=>9,
               _ if damage+guard==0=>3,_=>0};
            let attack=damage*hits*if target.is_none(){b.enemies.iter().filter(|e|e.hp>0).count()as i32}else{1};
            kill*100+(attack*8+guard.min(gap)*14+guard*2+mech*10)*4/(3+cost)+if cost==0{10}else{0}
        },
        EndTurn=>2,
        DiscardPotion{..}=>-600,
        DrinkPotion{..}=>if gap>=b.hp && gap>0{18}else{-10},
        _=>4,
      };
      (-val,i)
    }).collect();
    ranked.sort_unstable();
    ranked.into_iter().map(|x|x.1).collect()
}
