//! Public tactical estimates, never used to certify a transition or prune a proof.
use super::*;
use spire_engine::public::{CardFact,Enemy};
pub fn attack(e:&Enemy)->i32 {if e.hp>0{e.attack.map_or(0,|(x,n)|x*n as i32)}else{0}}
pub fn danger(b:&Board)->i32 {b.enemies.iter().map(attack).sum::<i32>()}
// Match Creature::is_beaten_sentinel on the PUBLIC observation only.
// Its real hit points stay in the simulator. The enemy still acts.
pub fn beaten(e:&Enemy)->bool{
    e.max_hp>=sts2_core::SENTINEL_HP_MIN||e.hp>=sts2_core::SENTINEL_HP_MIN
}
pub fn pending(b:&Board)->bool{b.enemies.iter().any(|e|e.hp>0&&beaten(e))}
pub fn hp(b:&Board)->i32 {b.enemies.iter().filter(|e|!beaten(e)).map(|e|e.hp.max(0)).sum()}
pub fn alive(b:&Board)->usize {b.enemies.iter().filter(|e|e.hp>0).count()}
pub fn power(v:&[(String,i32)],k:&str)->i32 {v.iter().find(|q|q.0==k).map_or(0,|q|q.1)}
pub fn vulnerable(e:&Enemy)->i32{power(&e.powers,"Vulnerable")}
pub fn incoming(b:&Board)->i32{(danger(b)-b.block).max(0)}
pub fn relic(b:&Board,k:&str)->bool{b.relics.iter().any(|q|q.0==k)}
pub fn potion(b:&Board,i:usize)->&str{b.potions.get(i).map_or("",|q|q)}
fn hits(x:&CardFact)->i32{
    match x.kind.as_str(){
        "TwinStrike"|"RipAndTear"|"DoubleStrike"|"DaggerSpray"=>2,
        "SwordBoomerang"|"Pummel"=>3+(x.level>0)as i32,_=>1
    }
}
pub fn hit(x:&CardFact,b:&Board,e:Option<&Enemy>)->i32{
    let strg=power(&b.powers,"Strength");
    let raw=match x.kind.as_str(){
        "BodySlam"=>b.block,"HeavyBlade"=>x.damage+(2+2*(x.level>0)as i32)*strg,
        "FiendFire"=>x.damage*(b.hand.len()as i32-1).max(0),
        "Whirlwind"=>x.damage*b.energy,_=>x.damage
    };
    let mut d=(raw+strg).max(0);
    if power(&b.powers,"Weak")>0{d=d*3/4}
    if e.is_some_and(|e|vulnerable(e)>0){d=d*3/2}
    d*hits(x)
}
pub fn booster(k:&str)->bool{matches!(k,"Inflame"|"DemonFormCard"|"Flex"|"LimitBreak"|"SpotWeakness"|"RageCard"|"CorruptionCard"|"DarkEmbraceCard"|"Offering"|"FeelNoPainCard"|"BarricadeCard"|"InfernoCard"|"StampedeCard")}
pub fn reveal(k:&str)->bool{matches!(k,"PommelStrike"|"ShrugItOff"|"BattleTrance"|"BurningPact"|"Offering"|"DaggerThrow"|"Backflip"|"Bloodletting"|"Havoc"|"Cascade"|"InfernalBlade"|"FlashOfSteel"|"Finesse"|"EscapePlan"|"MasterOfStrategy")}
pub fn rank(b:&Board,a:Action,style:u8)->i32{
    use Action::*;
    let gap=incoming(b);
    let enemy=|t:Option<u32>|t.and_then(|i|b.enemies.get(i as usize));
    let focus=|t|enemy(t).map_or(0,|e|((110-e.hp-e.block).clamp(0,100)+attack(e).min(40)*2+vulnerable(e).signum()*12));
    match a{
        EndTurn=>1,
        PlayCard{hand_idx,target}=>{
            let x=&b.hand[hand_idx];let k=x.kind.as_str();let e=enemy(target);
            let dmg=hit(x,b,e);
            let mut score=if x.cost==0{185}else{25};
            if x.card_type=="Attack"||dmg>0{
                score+=65+dmg.min(48)*7+focus(target);
                if style==1{score+=245}
                if e.is_some_and(|q|q.hp+q.block<=dmg){score+=720}
                if e.is_some_and(|q|q.hp+q.block>dmg&&vulnerable(q)==0)&&matches!(k,"Bash"|"MoltenFist"|"Uppercut"){score+=110}
            }
            if x.block>0{
                let amt=(x.block+power(&b.powers,"Dexterity")).clamp(0,gap);
                score+=amt*35+if amt>=3{if style==2{275}else{113}}else{0};
                if amt==0&&x.damage==0&&!reveal(k)&&!relic(b,"Orichalcum"){score-=20}
                if amt==0&&x.damage==0&&relic(b,"Orichalcum")&&gap<=6{score-=300}
            }
            if x.card_type=="Power"{score+=230+(hp(b)>120)as i32*120}
            if booster(k){score+=203}
            if reveal(k){score+=86}
            if matches!(k,"Thunderclap"|"Shockwave"|"BattleTrance"|"Offering"|"Intimidate"|"Disarm"|"Tremble"|"Armaments"){score+=220}
            if matches!(k,"Clumsy"|"Injury"|"AscendersBane"|"Wound"|"Dazed"){score=-8}
            score
        }
        DrinkPotion{potion_slot,target}=>{
            let p=potion(b,potion_slot);
            if p.contains("Smoke")||p.contains("Fairy")||p.contains("Entropic")||p=="FruitJuice"{return -400}
            let mut s=if gap>=b.hp||b.hp<15&&gap>=8 {250}else{-50};
            if gap>7&&p=="BlockPotion"{s+=90}
            if p=="FirePotion"&&enemy(target).is_some_and(|e|e.hp+e.block<=20&&attack(e)>3){s+=132}
            if style==3{s+=460}
            s+focus(target)/4
        }
        CombatResolveChoice{option:Some(j)}=>{
            let opt=b.choice.as_ref().and_then(|q|q.options.get(j as usize));
            let value=opt.map_or(0,|x|{
                let k=x.0.as_str();
                let mut v=if booster(k){50}else if reveal(k){30}else if matches!(k,"DefendIronclad"|"StrikeIronclad"){0}else if matches!(k,"Clumsy"|"Dazed"|"Wound"|"AscendersBane"|"Burn"|"Injury"|"Void"){ -100 }else{15};
                v+=x.1 as i32*16;
                if b.choice.as_ref().is_some_and(|p|p.kind.contains("Exhaust")||p.kind.contains("Discard")){-v}else{v}
            });
            400+value
        }
        CombatResolveChoiceTakeFirst{count:1..}=>330,
        CombatResolveChoice{..}|CombatResolveChoiceTakeFirst{..}=>40,
        _=>-500
    }
}

// Resource subsets for each public target. Bind one legal card, then rebuild
// the residual recipe after that card. The three styles use the same masks.
use kernel9::Binding;
pub fn choices(b:&Board,ops:&[Binding],style:usize)->Vec<usize>{
 let mut base=Vec::<(i32,usize)>::new();
 let mut used=0u32;
 for o in ops{
  if let Action::PlayCard{hand_idx,..}=o.run{used|=1<<hand_idx}
  base.push((rank(b,o.run,style as u8),o.index))
 }
 if used!=0 && b.hand.len()<=10 {
  let focus=b.enemies.iter().enumerate().filter(|(_,e)|e.hp>0).min_by_key(|(_,e)|e.hp+e.block);
  let gap=incoming(b);
  let mut best=(0,0);
  let mut recipes=vec![(0,0,0,0,0)];
  for (j,x) in b.hand.iter().enumerate(){
   if used&(1<<j)==0{continue}
   let cost=if x.cost<0{b.energy}else{x.cost};
   let dmg=if x.card_type=="Attack"{hit(x,b,focus.map(|v|v.1)).max(0)}else{0};
   let def=if x.block>0{(x.block+power(&b.powers,"Dexterity")).max(0)}else{0};
   let gain=if booster(&x.kind)||x.card_type=="Power"{25}else if reveal(&x.kind){10}else{0};
   for i in 0..recipes.len(){
    let (e,d,g,u,m)=recipes[i];if cost+e>b.energy{continue}
    let (d,g,u,m)=(d+dmg,g+def,u+gain,m|(1u32<<j));
    recipes.push((e+cost,d,g,u,m));
    let kill=focus.is_some_and(|(_,f)|d>=f.hp+f.block);
    let score=d*if style==1{6}else{3}+g.min(gap)*if style==2{15}else{8}+u+if kill{if alive(b)==1{1000}else{95}}else{0};
    if score>best.0{best=(score,m)}
   }
  }
  for (r,j) in &mut base{
   if let Action::PlayCard{hand_idx,target}=ops[*j].run{
    if best.1&(1<<hand_idx)!=0{*r+=340}
    if target.is_some()&&target==focus.map(|v|v.0 as u32){*r+=33}
   }
  }
 }
 base.sort_by_key(|(r,i)|(std::cmp::Reverse(*r),*i));
 base.into_iter().map(|x|x.1).collect()
}
