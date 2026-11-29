use spire_engine::environment::{Menu, Observation};
use sts2_core::run_manager::RunAction::*;
use spire_engine::public::CardFact;

pub fn id(s: &str) -> u16 {
    (s.bytes().fold(2166136261u32, |h,b| (h ^ b as u32).wrapping_mul(16777619)) % 8192) as u16
}
fn tag<T:std::fmt::Debug>(v:&mut Vec<u16>, k:&str, x:T) { v.push(id(&format!("{k}/{x:?}"))); }
fn card(v:&mut Vec<u16>, zone:&str,c:&CardFact) {
    tag(v,zone,&c.kind);
    tag(v,zone,(&c.kind,c.level));
    if !c.enchantments.is_empty() {tag(v,zone,&c.enchantments);}
    if c.affliction!="None" {tag(v,zone,&c.affliction);}
}
pub fn encode(o:&Observation)->(Vec<u16>,Vec<Vec<u16>>) {
    let r=&o.run;
    let mut s=vec![id(&r.phase)];
    tag(&mut s,"floor",r.floor/3);tag(&mut s,"act",r.act);
    let (hp,mhp,gold)=o.combat.as_ref().map_or((r.hp,r.max_hp,r.gold),|b|(b.hp,b.max_hp,b.gold));
    tag(&mut s,"hp",hp/5);tag(&mut s,"fraction",10*hp/mhp.max(1));tag(&mut s,"gold",gold/25);
    for c in &r.deck {card(&mut s,"deck",c);}
    let (relics,belt)=o.combat.as_ref().map_or((&r.relics,&r.potions),|b|(&b.relics,&b.potions));
    for x in relics {tag(&mut s,"relic",x);} for x in belt {tag(&mut s,"belt",x);}
    if let Some(b)=&o.combat {
        tag(&mut s,"energy",b.energy);tag(&mut s,"block",b.block/3);tag(&mut s,"turn",b.turn.min(12));
        for (z,pile) in [("hand",&b.hand),("discard",&b.discard),("exhaust",&b.exhaust),("top",&b.top),("bottom",&b.bottom),("play",&b.play)]{
            for c in pile {card(&mut s,z,c);}
        }
        for (c,n) in &b.bag {tag(&mut s,"draw",(&c.kind,c.level,n));}
        for e in &b.enemies {
            tag(&mut s,"enemy",&e.kind);tag(&mut s,"hp_enemy",e.hp/5);tag(&mut s,"intent",(&e.kind,&e.intent,&e.attack));
            tag(&mut s,"previous",(&e.previous_intent,e.consecutive));
            for p in &e.powers {tag(&mut s,"enemy_power",p);}
        }
        for p in &b.powers {tag(&mut s,"power",p);}
    } else {
        for (coord,room,edges) in &r.map {tag(&mut s,"map",(coord,room,edges));}
        tag(&mut s,"location",r.route.last());tag(&mut s,"event",&r.event);
    }
    let Menu::Run(menu)=&o.bindings else {unreachable!()};
    let actions=menu.iter().enumerate().map(|(i,a)|{
        let kind=o.menu[i].split_whitespace().next().unwrap();
        let mut v=vec![id(kind),id(&o.menu[i])];
        match *a {
            PlayCard{hand_idx,target}=>if let Some(b)=&o.combat {
                let c=&b.hand[hand_idx];card(&mut v,"source",c);
                tag(&mut v,"card_stats",(c.cost,c.damage,c.block));
                if let Some(e)=target.and_then(|j|b.enemies.get(j as usize)) {
                    tag(&mut v,"target",(&e.kind,e.hp/4,e.block/4));tag(&mut v,"target_intent",&e.attack);
                }
            },
            DrinkPotion{potion_slot,..}|UsePotionOutOfCombat{potion_slot}|DiscardPotion{potion_slot}=>{
                let slots=o.combat.as_ref().map_or(&r.potion_slots,|b|&b.potion_slots);
                tag(&mut v,"source",slots.iter().position(|x|*x as usize==potion_slot).and_then(|j|belt.get(j)));
            },
            CombatResolveChoice{option:Some(j)}=>tag(&mut v,"select",o.combat.as_ref().and_then(|b|b.choice.as_ref()).and_then(|c|c.options.get(j)).map(|x|&x.0)),
            Move{col}=>{let next=r.route.last().map_or(0,|c|c.1+1);
                for p in r.map.iter().filter(|p| p.0==(col,next)){tag(&mut v,"room",&p.1);tag(&mut v,"branches",p.2.len());}
            },
            PickCardReward{idx:Some(j)}=>tag(&mut v,"pick",r.card_reward.get(j)),
            EventChoice{idx}=>tag(&mut v,"option",r.options.get(idx)),
            RestOption{idx}=>tag(&mut v,"rest",r.rest_options.get(idx)),
            SmithCard{idx}|RemoveDeckCard{idx}|UpgradeDeckCard{idx}|TransformDeckCard{idx}|EnchantDeckCard{idx}|ShopRemoveCard{deck_idx:idx}=>if let Some(c)=r.deck.get(idx){card(&mut v,"modify",c);},
            ShopBuyCard{idx}=>if let Some((Some(c),price,_))=r.shop.as_ref().and_then(|x|x.cards.get(idx)){card(&mut v,"buy",c);tag(&mut v,"price",price/10);},
            ShopBuyRelic{idx}=>tag(&mut v,"buy",r.shop.as_ref().and_then(|x|x.relics.get(idx))),
            ShopBuyPotion{idx}=>tag(&mut v,"buy",r.shop.as_ref().and_then(|x|x.potions.get(idx))),
            PickBossRelic{idx}=>tag(&mut v,"boss",r.boss_relics.get(idx)),
            TakeReward{idx}|SkipReward{idx}=>tag(&mut v,"reward",r.rewards.get(idx)),
            _=>{}
        }
        for (k,x) in o.rows[i].iter().enumerate(){if *x!=0.{tag(&mut v,"row",(k,x.round() as i32));}}
        v
    }).collect();
    (s,actions)
}

