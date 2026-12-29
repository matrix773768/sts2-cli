//! Optional low-cost reserve use in simulations. No action is executed on the physical run
//! unless the full root search subsequently chooses it. Forecasts are deliberately rough.
use super::*;
use tactics8::*;
fn amount(b:&Board)->(i32,i32,i32){
    let dex=power(&b.powers,"Dexterity");
    let mut block=0;let mut attacks=0;let mut demand=0;
    for x in &b.hand{
        if x.card_type=="Attack"{demand+=x.cost.max(0)}
        if x.cost<=b.energy{
            if x.block>0{block+=(x.block+dex).max(0)}
            if x.card_type=="Attack"{attacks+=1}
        }
    }
    if power(&b.powers,"Frail")>0{block=block*3/4}
    (block,attacks,demand)
}
pub fn suggest(f:&Frame,style:usize)->Option<usize>{
    let v=f.view();let b=v.combat.unwrap();
    if b.choice.is_some()||b.potions.is_empty(){return None}
    let now=incoming(b);
    let (guard,hits,demand)=amount(b);
    let debt=(now-guard).max(0);
    let panic=debt>=b.hp;
    let low=b.hp<=18;
    let long=hp(b)>115;
    let many=alive(b)>1;
    let bonus=relic(b,"ReptileTrinket")&&hits>0;
    let mut best=(0,None);
    for (i,a)in v.menu.iter().enumerate(){
        if Some(i)==v.masked{continue}
        let &Action::DrinkPotion{potion_slot,target}=a else{continue};
        let foe=target.and_then(|j|b.enemies.get(j as usize));
        let atk=foe.map_or(0,attack);
        let need=foe.map_or(999,|e|e.hp+e.block);
        let p=potion(b,potion_slot);
        let weight=match p{
            "BlockPotion" if panic||debt>=if low||bonus{5}else{8}=>85+debt.min(12),
            "BloodPotion" if b.max_hp-b.hp>=14&&(debt>3||low)=>80,
            "FirePotion" if need<=20&&(atk>=5||!many&&debt>=6||panic)=>100+atk,
            "ExplosiveAmpoule" if many&&b.enemies.iter().any(|e|e.hp>0&&e.hp+e.block<=10&&attack(e)>=4)=>97,
            "WeakPotion" if debt>=6&&atk>=16&&foe.is_some_and(|e|power(&e.powers,"Weak")==0)=>59+atk.min(30),
            "SpeedPotion" if now>=10&&guard>=7&&debt>=6=>78,
            "EnergyPotion" if b.energy==0&&demand>=1&&(panic||debt>=6&&b.hand.iter().any(|c|c.block>0))=>73,
            _ if style<2=>0,
            "RegenPotion" if b.max_hp-b.hp>=9&&(long||b.hp<30)=>70,
            "StrengthPotion"|"DexterityPotion"|"PowerPotion"|"HeartOfIron"|"LiquidBronze" if long&&b.turn<=2=>61,
            "FlexPotion" if hits>=2&&b.energy>=2&&(long||many||debt>5)=>48,
            "VulnerablePotion" if hits>=2&&b.energy>=2&&need>=20&&foe.is_some_and(|e|vulnerable(e)==0)=>42+atk.min(20),
            "SwiftPotion"|"SkillPotion"|"AttackPotion" if debt>=10&&b.hand.len()<=6=>36,
            "EnergyPotion" if b.energy<=1&&demand>=b.energy+2&&debt>=5=>35,
            _=>0
        };
        if weight>best.0{best=(weight,Some(i))}
    }
    best.1
}
