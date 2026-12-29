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
pub fn cost(b:&Board,op:Action)->f64{
    match op{
        Action::DrinkPotion{potion_slot,..}=>{
            let v=match potion(b,potion_slot){
                "SmokeBomb"=>18.,"FruitJuice"|"BloodPotion"|"RegenPotion"=>0.4,"FlexPotion"|"SpeedPotion"|"PotionOfBinding"=>3.6,
                "EntropicBrew"=>1.5,"FirePotion"|"StrengthPotion"|"DexterityPotion"|"PowerPotion"=>7.,_=>5.2
            };
            v*if b.hp<18{0.45}else if b.potions.len()>=2{0.74}else{1.0}
        }
        Action::DiscardPotion{..}=>18.,_=>0.
    }
}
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
pub fn order(f:&Frame,style:u8,limit:usize)->Vec<usize>{
    let v=f.view();let b=v.combat.unwrap();
    let mut a=(0..v.menu.len()).filter(|&i|Some(i)!=v.masked).collect::<Vec<_>>();
    a.sort_by_cached_key(|&i|(-rank(b,v.menu[i],style),i));
    let mut u=Vec::new();
    for &i in &a{
        if let Action::PlayCard{hand_idx,target}=v.menu[i]{
            if u.iter().any(|&k|matches!(v.menu[k],Action::PlayCard{hand_idx:j,target:q} if target==q&&b.hand[j]==b.hand[hand_idx])){continue}
        }
        if matches!(v.menu[i],Action::DiscardPotion{..})&&!u.is_empty(){continue}
        u.push(i);
        if u.len()==limit{break}
    }
    if u.len()==1&&limit>1&&a.len()>1{u.push(a[1])}
    u
}
pub fn tail(b:&Board)->f64{
    let pow=|s|power(&b.powers,s)as f64;
    let pressure=hp(b)as f64;
    if pending(b)&&pressure==0.{
        // Used only as a proposal hint or a hard truncation tail. Actual
        // simulations continue through the visible DeathBlow transition.
        let stack=b.enemies.iter().map(|e|power(&e.powers,"SteamEruption")).max().unwrap_or(0);
        return (stack.max(incoming(b))as f64*0.75).max(0.)
    }
    let scale=(pressure/85.).clamp(0.03,1.9);
    let threat=alive(b).saturating_sub(1)as f64;
    let mut tempo=pow("Strength")*1.45+pow("Dexterity")*1.3 +pow("PlatedArmor")*0.66
        +pow("DemonForm").min(3.)*4.0+pow("Metallicize")*1.6+pow("Barricade")*2.
        +pow("FeelNoPain")*1.2+pow("DarkEmbrace")*2.+pow("Corruption")*3.+pow("Rage")*1.2
        +pow("Buffer")*4.0+pow("Stampede")*5.5+pow("Inferno")*1.1
        -pow("Weak").min(2.)*1.4-pow("Frail").min(2.)*1.6-pow("Vulnerable").min(2.)*2.0;
    let mut other=0.;
    for e in &b.enemies{
        if e.hp<=0{continue}
        other+=power(&e.powers,"Strength")as f64*0.9-power(&e.powers,"Weak").min(2)as f64*1.7
            -vulnerable(e).min(2)as f64*1.65 + e.block.max(0)as f64*0.12;
    }
    tempo=tempo.clamp(-15.,35.);
    let risk=(incoming(b)-7).max(0)as f64;
    let burden=(pressure*0.292+threat*5.6+scale.min(1.)*other-scale*tempo + risk*0.32).max(0.);
    burden.min(180.)+0.45*(burden-b.hp as f64).max(0.)
}
pub fn immediate(b:&Board)->f64{
    let short=incoming(b)as f64;
    short+if short>=b.hp as f64{45.}else{0.}
}
