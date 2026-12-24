//! Public hand planner. A projected subset is a search proposal, never an accepted transition.
//! Slot uniqueness up to ten cards. Each card contributes only one target in a solver pass.
//! Native alternatives remain in the frontier. Resolve the slot again after every action.
use super::*;
use spire_engine::public::{Board,CardFact};
fn stacks(x:&[(String,i32)],p:&str)->i32{x.iter().find(|(s,_)|s==p).map_or(0,|x|x.1)}
fn threat(b:&Board)->i32{b.enemies.iter().filter(|e|e.hp>0).filter_map(|e|e.attack).map(|(d,h)|d.max(0)*h as i32).sum()}
#[derive(Clone,Copy,Default)]
struct Item {
    menu:usize,slot:usize,cost:i32,hit:[i32;12],guard:i32,weak:i32,vuln:u16,bonus:i32,
    priority:i32,exhaust:bool,gain:i32,extra:i32,reveal:bool,punch:i32,late:i32
}
fn estimate(b:&Board,c:&CardFact,x:&mut Item,t:Option<u32>,gap:i32){
    let a=c.kind.as_str();let up=i32::from(c.level>0);
    let mut base=if a=="BodySlam"{b.block}else{c.damage};
    x.cost=c.cost.max(0);
    if a=="PerfectedStrike"{
        let strike=|c:&CardFact|i32::from(c.kind.contains("Strike"));
        let n:i32=b.hand.iter().chain(&b.discard).chain(&b.top).chain(&b.bottom).chain(&b.play).map(strike).sum::<i32>()
          + b.bag.iter().map(|(c,n)|*n as i32*strike(c)).sum::<i32>();
        base+=(2+up)*n;
    }
    let dex=stacks(&b.powers,"Dexterity");
    let frail=stacks(&b.powers,"Frail")>0;
    let st=stacks(&b.powers,"Strength");let weak=stacks(&b.powers,"Weak")>0;
    if c.block>0 {x.guard=(c.block+dex).max(0)*if frail{3}else{4}/4;}
    let mut target_vuln=0;
    let mut targets=0;
    let mut sum_hp=0;
    let mut dangerous=0;
    let mut exposed=0;
    for (i,e)in b.enemies.iter().take(if cfg().variant>=5{12}else{6}).enumerate(){
        if e.hp<=0{continue}
        sum_hp+=e.hp;
        if t.is_some_and(|k|k as usize!=i){continue}
        targets+=1;
        let v=stacks(&e.powers,"Vulnerable").max(0);
        target_vuln+=v;
        let hits=match a{
            "TwinStrike"|"FightMe"|"Thrash"=>2,
            "Pummel"|"Conflagration"=>4+up,
            "SwordBoomerang"=>3+up,"Whirlwind"=>b.energy.max(0),
            "Dismantle" if v>0=>2,_=>1
        };
        let raw=if a=="Bully"{base+(2+up)*v}else{base};
        let mut dmg=if raw<=0{0}else{(raw+st).max(0)};
        dmg=dmg*(if weak{3}else{4})*(if v>0{3}else{2})/8;
        let attack=e.attack.map_or(0,|(d,n)|d*n as i32).max(0);
        dangerous+=attack;
        if dmg>0{
            if cfg().variant>=5 {
                let cap=stacks(&e.powers,"HardToKill");
                if cap>0{dmg=dmg.min(cap);}
            }
            let h=hits*(c.replay.max(0)+1);
            x.punch+=h;
            x.hit[i]=dmg*h;
            if stacks(&e.powers,"Thorns")>0{x.bonus-=stacks(&e.powers,"Thorns")*h*9;}
            if e.hp+e.block<=x.hit[i]{x.priority+=100+attack;}
            if e.hp<24 && attack>0{exposed+=3;}
        }
        if matches!(a,"Bash"|"Uppercut"|"Thunderclap"|"Shockwave"|"Taunt"|"Tremble"|"Dominate")&&v==0{x.vuln|=1<<i;}
    }
    if cfg().variant>=5 && b.enemies.iter().filter(|e|e.hp>0).count()>1{
        distribute(b,t,x,base);
    }
    let until=if sum_hp>65{3}else if sum_hp>22{2}else{1};
    let useful=b.energy>x.cost;
    let hand_attacks=b.hand.iter().filter(|c|c.card_type=="Attack").count()as i32;
    let defense=match a{"Uppercut"|"Shockwave"|"Intimidate"|"Clothesline"|"Neutralize"=>dangerous/4,_=>0};
    x.weak=defense;
    x.bonus+=exposed*2;
    match a {
        "SetupStrikeCard"=>{x.extra=2+up;x.priority+=35;x.bonus+=6;},
        "Inflame"=>{x.extra=2+up;x.bonus+=(2+up)*10*(until-1);x.priority+=48;},
        "DemonForm"=>{x.bonus+=if sum_hp>75{115}else{10};x.priority+=6;},
        "FightMe"=>{x.extra=3+up;x.priority+=24;x.bonus+=(until-1)*24-10;},
        "Bash"|"Taunt"|"Thunderclap"|"Tremble"|"Shockwave"|"Dominate"|"Uppercut"=>{
           x.priority+=42;
           x.bonus+=if target_vuln==0{(until-1)*15*targets.min(2)+8}else{5};
           if a=="Dominate"{x.extra=target_vuln+1+up;x.bonus+=x.extra*(until-1)*11;}
           if matches!(a,"Uppercut"|"Shockwave"){x.bonus+=10*(until-1);}
        },
        "MoltenFist" if target_vuln>0=>{x.bonus+=13;x.priority+=12;},
        "ExpectAFight"=>{x.gain=hand_attacks;x.priority+=60;},
        "Bloodletting"=>{x.gain=2+up;x.bonus-=if b.hp<=5{300}else{29};x.priority+=4;},
        "Unrelenting"=>{if hand_attacks>1{x.gain=1;x.bonus+=11;}x.priority+=24;},
        "Hemokinesis"|"Breakthrough"=>x.bonus-=if b.hp<=4{300}else{20},
        "PommelStrike"|"ShrugItOff"|"FlashOfSteel"|"Dropkick"|"Finesse"=>{
           x.reveal=true;x.bonus+=if useful{20+up*7}else{2};x.priority+=if useful{18}else{-9};
        },
        "Offering"=>{x.gain=2;x.reveal=true;x.bonus+=if b.hp>8{13}else{-220};x.priority+=28;},
        "BattleTrance"|"BurningPact"|"Berserk"=>{
           x.reveal=true;x.bonus+=if useful{50}else{3};x.priority+=if useful{47}else{-20};
        },
        "Armaments"|"Flex"|"RageCard"|"OneTwoPunchCard"=>{x.bonus+=if useful{39}else{3};x.priority+=37;},
        "Disarm"|"FlameBarrier"=>x.bonus+=(until-1)*17+defense*6,
        "InfernalBlade"|"JackOfAllTrades"|"Discovery"=>{x.reveal=true;x.priority+=20;x.bonus+=67;},
        "Cinder"|"Thrash"=>{x.exhaust=true;x.priority-=15;},
        "Anger"|"Clash"=>x.priority+=5,
        "BodySlam"=>{x.late=1;x.priority-=30;},
        "StampedeCard"|"Corruption"|"Barricade"|"FeelNoPain"|"DarkEmbrace"=>x.bonus+=(until-1)*36+13,
        "Slimed"|"Wound"|"Dazed"|"Infection"=>x.bonus-=4,
        "ParticleWall" if gap==0=>x.bonus-=60,
        _ if c.card_type=="Power"=>x.bonus+=(until-1)*23+9,
        _ if base==0&&x.guard==0=>x.bonus+=12,_=>{}
    }
    if a=="SwordBoomerang"&&targets>1{
        for d in &mut x.hit{*d/=targets;}x.reveal=true;
    }
    if x.cost==0&&a!="ParticleWall"{x.bonus+=3;}
    if c.affliction!="None"{x.bonus-=3;}
}
// The values are proposal priorities in integer units, not game damage.
// Setup, low remaining HP and imminent threats matter more than slot order.
// A summon can cease to matter if a reachable leader is defeated.
fn distribute(b:&Board,t:Option<u32>,x:&mut Item,base:i32){
    let mut leaders=0;let mut hp=0;
    for e in &b.enemies{
        if e.hp>0 && stacks(&e.powers,"Minion")==0{leaders+=1;hp+=e.hp+e.block;}
    }
    let Some(i)=t.map(|k|k as usize).filter(|&k|k<12 && k<b.enemies.len())else{return;};
    let e=&b.enemies[i];let h=e.hp+e.block;
    let asleep=stacks(&e.powers,"Slumber")+stacks(&e.powers,"Asleep")>0;
    let minion=stacks(&e.powers,"Minion")>0;
    let atk=e.attack.map_or(0,|(d,n)|d*n as i32).max(0);
    let cheap=stacks(&e.powers,"Strength").max(0);
    let mut w=(26-h/2).max(0)+atk.min(15)+cheap.min(9)*2;
    w+=(e.max_hp-e.hp).clamp(0,24)/2;
    w-=e.block.min(18)*3;
    if e.intent.as_deref()==Some("Buff"){w+=11;}
    if leaders==1{
        let fast=hp<=44+14*b.energy.min(4) + 4*stacks(&b.powers,"Strength").max(0).min(12);
        if minion&&fast{w-=98;}
        if minion&&stacks(&e.powers,"Hatch")>0{w-=140;}
        if !minion&&fast{w+=114;}
        if !minion&&!fast && hp>=155{w-=26;}
    }
    if asleep{w-=195;x.priority-=35;}
    if base>0 || x.vuln!=0 || x.weak>0{x.bonus+=w;}
}
fn choose_item(c:&CardFact)->i32{
    let a=c.kind.as_str();
    c.damage*4+c.block*3+match a{
      "PerfectedStrike"|"Whirlwind"|"Immolate"|"FightMe"|"Offering"|"Dominate"|"Uppercut"=>65,
      "Anger"|"Inflame"|"BattleTrance"|"PommelStrike"|"SetupStrikeCard"=>41,
      "StrikeIronclad"|"DefendIronclad"=>-7,
      _ if c.card_type=="Status"||c.card_type=="Curse"=>-120,_=>0}
}
fn potion(b:&Board,slot:usize,t:Option<u32>,gap:i32,flags:usize)->i32{
    let name=b.potions.get(slot).map_or("",String::as_str);
    let hp=b.enemies.iter().map(|e|e.hp.max(0)).sum::<i32>();
    let depth=if hp>90{14}else if hp>30{6}else{0};
    let attack=b.hand.iter().filter(|c|c.card_type=="Attack"&&c.cost<=b.energy).count()as i32;
    let need=(gap.min(b.hp)*2).min(28);
    let open=b.energy>=2;
    let v=match name{
      "BlockPotion"|"DexterityPotion"|"SwiftPotion" if gap>5=>26+need,
      "VulnerablePotion"|"FlexPotion"|"StrengthPotion"|"FuryPotion" if attack>=2||open=>28+depth,
      "EnergyPotion" if b.energy<=1&&b.hand.len()>1=>34,
      "FirePotion" if t.and_then(|j|b.enemies.get(j as usize)).is_some_and(|e|e.hp+e.block<=20)=>62,
      "BloodPotion" if b.hp+16<=b.max_hp=>25,
      "BloodPotion"=>-30,
      "Clarity"|"BottledPotential"|"AttackPotion"|"SkillPotion"|"PowerPotion"|"ColorlessPotion" if open=>25+depth,
      _ if open=>17+depth,
      _=>-3
    };
    let danger=if gap>=b.hp{55}else{0};
    if flags==1{-10+danger}else{v+need+danger+if b.potions.len()>=2{6}else{0}}
}
#[derive(Clone,Copy,Default)]
struct Total { cost:i32, guard:i32, hit:[i32;12], weak:i32, gain:i32, extra:i32, bonus:i32, vuln:u16, punch:i32,late:i32,maxp:i32 }
fn plus(mut a:Total,x:&Item)->Total{
    a.cost+=x.cost;a.guard+=x.guard;a.weak+=x.weak;a.gain+=x.gain;a.extra+=x.extra;a.bonus+=x.bonus;
    for i in 0..12{a.hit[i]+=x.hit[i];}
    a.punch+=x.punch;a.late+=x.late;a.maxp=a.maxp.max(x.priority);a.vuln|=x.vuln;a
}
fn utility(b:&Board,a:Total,gap:i32,hits:i32,price:i32)->i32{
    if a.cost>b.energy+a.gain{return -100000;}
    let mut cut=0;let mut dead=true;let mut damage=0;let mut kills=0;
    let mut vuln=0;
    for (i,e)in b.enemies.iter().take(if cfg().variant>=5{12}else{6}).enumerate(){
        if e.hp<=0{continue}
        let dmg=a.hit[i]+if a.late!=0{a.guard}else{0};
        if a.vuln&(1<<i)!=0&&dmg>6{vuln+=(dmg-6)/3;}
        damage+=dmg.min(e.hp+e.block);
        if dmg>=e.hp+e.block{kills+=1;cut+=e.attack.map_or(0,|(d,n)|d*n as i32).max(0);}
        else{dead=false;}
    }
    let block=(a.guard+a.weak+cut).min(gap);
    let mut trigger=0;
    if cfg().variant>=5 {
        let mut taken=b.block+a.guard;
        for (i,e) in b.enemies.iter().take(12).enumerate(){
            if e.hp<=0||e.hp+e.block<=a.hit[i]{continue}
            if let Some((d,n))=e.attack{
                if taken>0 && taken>=d && stacks(&e.powers,"Imbalanced")>0 {trigger+=83;}
                taken=(taken-d*n as i32).max(0);
            }
        }
    }
    let spare=(b.energy+a.gain-a.cost).max(0);
    let shields=if gap>=b.hp && block>gap-b.hp{500}else{0};
    let damage_value=(damage+vuln+a.extra*a.punch.min(hits))*price;
    if dead&&b.enemies.len()<=if cfg().variant>=5{12}else{6}{return 6000+a.bonus.min(0)+spare*2;}
    damage_value+trigger+block*12+shields+kills*44+a.bonus+a.guard.min(8)+spare.min(3)
}
// A slot mask never consumes two targets of one physical card. A fixed tie order
// picks the lead for each proposed subset. Other targets retain individual offers.
pub(super) fn solve(v:View,stage:usize,path:&[usize])->Vec<usize>{
    let b=v.combat.unwrap();
    let gap=(threat(b)-b.block).max(0);
    let flags=cfg().variant;
    let price=if stage==3 && anchor::price()>0{anchor::price()}else{match flags{3=>4,4=>10,_=>6}};
    let mut ranks=vec![i32::MIN;v.menu.len()];
    let mut items=[Item::default();10];
    let mut best=[i32::MIN;10];let mut size=0;
    let mut who=[-1i32;10];let mut maxcard=0;
    let mut pot=vec![];
    let mut nattack=0;
    for (i,a)in v.menu.iter().enumerate(){
        if Some(i)==v.masked{continue}
        match *a{
          PlayCard{hand_idx,target} if hand_idx<10=>{
            let card=&b.hand[hand_idx];let mut x=Item{menu:i,slot:hand_idx,..Default::default()};
            estimate(b,card,&mut x,target,gap);
            let seq=plus(Total::default(),&x);
            let w=utility(b,seq,gap,0,price);
            let w=w+if focus(v,target){145}else{0};
            ranks[i]=w*10+x.priority;
            maxcard=maxcard.max(w);
            if w>best[hand_idx] || (flags<5 && w==best[hand_idx]){
              if who[hand_idx]<0{who[hand_idx]=size as i32;size+=1;}
              best[hand_idx]=w;items[who[hand_idx]as usize]=x;
            }
          },
          DrinkPotion{potion_slot,target}=>pot.push((i,potion(b,potion_slot,target,gap,flags))),
          EndTurn=>ranks[i]=20,
          DiscardPotion{..}=>ranks[i]=-9000,
          CombatResolveChoice{option}=>{
            ranks[i]=if let Some(ch)=&b.choice{
                let val=option.and_then(|j|ch.options.get(j)).and_then(|t|t.2.as_ref()).map_or(0,choose_item);
                if ch.kind.contains("Discard")||ch.kind.contains("Exhaust"){if option.is_some(){40-val}else{0}}
                else{val+if option.is_some(){2}else{0}}
            }else{0};
          },
          _=>ranks[i]=4
        }
    }
    let cards=&items[..size];
    for x in cards{nattack+=i32::from(x.punch>0);}
    let mut optimum=0;
    let mut best_mask=0;
    if size>0{
      let mut dp=Vec::with_capacity(1<<size);
      dp.push(Total::default());
      for mask in 1usize..1<<size{
        let bit=mask.trailing_zeros()as usize;
        let a=plus(dp[mask&(mask-1)],&cards[bit]);dp.push(a);
        let val=utility(b,a,gap,nattack+2,price);
        if val>optimum{optimum=val;best_mask=mask;}
      }
      for (j,x)in cards.iter().enumerate(){
        if best_mask&(1<<j)==0{continue}
        let order=x.priority+(if x.cost==0{8}else{0})+if x.exhaust{-6}else{0}
            +if x.reveal&&b.energy>x.cost{9}else{0};
        ranks[x.menu]=(optimum*10+order+55).max(ranks[x.menu]);
      }
    }
    for (i,v)in pot{
        let conserve=if stage==6{12}else{0};
        ranks[i]=if v>36+conserve&&optimum<4400{optimum*10+100+v}
           else{(v-16)*6+maxcard.min(60)};
    }
    if path.len()>12{
      for (i,a)in v.menu.iter().enumerate(){if *a==EndTurn{ranks[i]=1000000;}}
    }
    let mut order:Vec<_>=(0..v.menu.len()).filter(|i|Some(*i)!=v.masked).collect();
    order.sort_unstable_by_key(|&i|(std::cmp::Reverse(ranks[i]),i));
    order
}
pub(super) fn advantage(v:View,i:usize,price:i32)->i32{
    let b=v.combat.unwrap();
    let gap=(threat(b)-b.block).max(0);
    let damage:i32=b.enemies.iter().map(|e|e.hp.max(0)).sum();
    let tail=match v.menu[i]{
        PlayCard{hand_idx,target}=>{
            let mut x=Item::default();estimate(b,&b.hand[hand_idx],&mut x,target,gap);
            utility(b,plus(Total::default(),&x),gap,0,price)+x.priority/3
        },
        EndTurn=>10,
        DrinkPotion{potion_slot,target}=>potion(b,potion_slot,target,gap,2),
        DiscardPotion{..}=>-200,_=>20
    };
    12*(b.hp-gap)-price*damage+b.energy.min(5)*20+tail
}
thread_local!{static MARK:Cell<Option<(usize,i32)>>=const{Cell::new(None)};}
pub(super) fn first(v:View,next:usize,reference:bool){
    let mark=if cfg().variant==6 && !reference{
        if let PlayCard{target:Some(k),..}=v.menu[next]{
            let b=v.combat.unwrap();
            if b.enemies.iter().filter(|e|e.hp>0).count()>1{
                b.enemies.get(k as usize).map(|e|(k as usize,e.max_hp))
            }else{None}
        }else{None}
    }else{None};
    MARK.with(|m|m.set(mark));
}
pub(super) fn forget(){MARK.with(|m|m.set(None));}
fn focus(v:View,target:Option<u32>)->bool{
    if cfg().variant!=6{return false}
    MARK.with(|m|m.get()).is_some_and(|(slot,mx)|target==Some(slot as u32) &&
       v.combat.unwrap().enemies.get(slot).is_some_and(|e|e.max_hp==mx && e.hp>0))
}
