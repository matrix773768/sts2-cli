use super::*;
use spire_engine::entity_input::{Kind as K,M,View};
use spire_engine::public::Enemy;
use sts2_core::monster_ai::{MonsterAi,MonsterState};
use sts2_core::{MonsterKind,monsters::Intent};
use std::collections::HashMap;
use std::sync::OnceLock;

pub fn local(s:&Sample,v:View,upgrade:bool)->Sample{
    let b=v.combat.unwrap();
    let money=b.relics.iter().any(|(r,_)|r=="SealOfGold") ||
        b.hand.iter().chain(&b.top).chain(&b.bottom).chain(&b.discard).chain(&b.exhaust).chain(&b.play)
           .chain(b.bag.iter().map(|(c,_)|c)).any(|c|c.kind.starts_with("MyShinies"));
    let mut out=Sample{entities:vec![],values:vec![],text:s.text.clone(),actions:s.actions.clone()};
    let mut ids=vec![M;s.entities.len()];
    let remap=|ids:&[i32],i:i32|usize::try_from(i).ok().map_or(M,|j|ids[j]);
    for (i,e) in s.entities.iter().enumerate(){
        let parent=remap(&ids,e.parent);
        if parent==M && e.kind!=K::Player as i32{continue}
        ids[i]=out.entities.len() as i32;
        let mut copy=*e;copy.parent=parent;copy.value_offset=out.values.len() as i32;
        let vals=&s.values[e.value_offset as usize..(e.value_offset+e.value_count)as usize];
        out.values.extend_from_slice(vals);
        let x=&mut out.values[copy.value_offset as usize..];
        if e.kind==K::Player as i32 && !money{x[8]=M;}
        if upgrade && e.kind==K::Enemy as i32{x[4]=M;x[5]=M;}
        if e.kind==K::Option as i32 && x.len()>2{x[2]=remap(&ids,x[2]);}
        if e.kind==K::Pick as i32 && !x.is_empty(){x[0]=remap(&ids,x[0]);}
        out.entities.push(copy);
    }
    for action in &mut out.actions{action.source=remap(&ids,action.source); action.target=remap(&ids,action.target);}
    out
}

type Ruleset=HashMap<String,MonsterAi>;
fn rules()->&'static Ruleset{
    static TABLE:OnceLock<Ruleset>=OnceLock::new();
    TABLE.get_or_init(||{
        use sts2_content::monsters::{act1_overgrowth::*,act1_weak::*,act1_underdocks::*,act2_hive::*};
        let mut t=HashMap::new();
        for (id,mut a) in [(MonsterKind::BruteRubyRaider,create_brute_ruby_raider_ai()),
          (MonsterKind::CrossbowRubyRaider,create_crossbow_ruby_raider_ai()),(MonsterKind::TrackerRubyRaider,create_tracker_ruby_raider_ai()),
          (MonsterKind::SpinyToad,create_spiny_toad_ai()),(MonsterKind::ShrinkerBeetle,create_shrinker_beetle_ai()),
          (MonsterKind::FuzzyWurmCrawler,create_fuzzy_wurm_crawler_ai()),(MonsterKind::Seapunk,create_seapunk_ai()),
          (MonsterKind::CubexConstruct,create_cubex_construct_ai()),
          (MonsterKind::AssassinRubyRaider,create_assassin_ruby_raider_ai()),(MonsterKind::AxeRubyRaider,create_axe_ruby_raider_ai()),
          (MonsterKind::Mawler,create_mawler_ai()),(MonsterKind::BygoneEffigy,create_bygone_effigy_ai()),
          (MonsterKind::LeafSlimeS,create_leaf_slime_s_ai()),(MonsterKind::TwigSlimeS,create_twig_slime_s_ai()),
          (MonsterKind::BowlbugSilk,create_bowlbug_silk_ai())]{
            sts2_content::ascension_scaling::apply_ascension_attack_scaling(&mut a,id,10);
            t.insert(format!("{id:?}"),a);
        }
        t
    })
}
fn described(intents:&[Intent])->Vec<(u16,f32)>{
    let mut result=vec![];
    for i in intents{
        let (token,amount)=match *i{
            Intent::Attack{damage}=>{result.push((6884,1.));(6880,damage)},
            Intent::MultiAttack{damage,hits}=>{result.push((6884,hits as f32));(6881,damage)},
            Intent::Defend{block}=>(6882,block),
            Intent::Buff{kind,amount}|Intent::Debuff{kind,amount}=>{
                let name=format!("{kind:?}");
                let code=match name.as_str(){"Strength"=>6890,"Thorns"=>6891,"Frail"=>6892,"Weak"=>6893,"Vulnerable"=>6894,_=>6895};
                if amount!=0{result.push((code,amount as f32/8.));}
                (if matches!(i,Intent::Buff{..}){6885}else{6886},0)
            },
            _=>(6898,0)
        };
        result.push((token,1.));if amount!=0{result.push((6883,amount as f32/16.));}
    }
    result
}
fn intent_features(e:&Enemy,future:bool)->Option<Vec<(u16,f32)>>{
    let species=e.kind.strip_prefix("MonsterId(\"")?.strip_suffix("\")")?;
    let ai=rules().get(species)?;
    let mut result=None;
    for (_,s) in ai.states.iter(){
        let MonsterState::Move(m)=s else{continue};
        if m.intents.iter().map(|i|format!("{:?}",i.kind())).ne(e.visible_intents.iter().cloned()){continue}
        if species=="SpinyToad" && e.intent.as_deref()==Some("Attack"){
            let spines=e.powers.iter().any(|(p,n)|p=="Thorns" && *n>0);
            if (m.id=="EXPLOSION")!=spines{continue}
        }
        let z=if future {
            let MonsterState::Move(successor)=ai.states.get(m.follow_up?)? else{return None};
            described(&successor.intents)
        }else{described(&m.intents)};
        if result.as_ref().is_some_and(|old|old!=&z){return None} result=Some(z);
    }
    result
}
pub fn forecast(s:&Sample,p:&mut Packed,v:View)->[usize;2]{
    let b=v.combat.unwrap();
    let mut counts=[0;2];
    let mut extra=vec![vec![];p.ends.len()];
    for (i,e) in s.entities.iter().enumerate(){
        if e.kind!=K::Enemy as i32 {continue}
        let enemy=&b.enemies[e.position as usize];
        if enemy.hp<=0 {continue}
        if let Some(tokens)=intent_features(enemy,true){extra[i]=tokens;counts[0]+=1;}else{extra[i].push((6899,1.));counts[1]+=1;}
        if let Some(tokens)=intent_features(enemy,false){extra[i].extend(tokens.into_iter().map(|(k,w)|(k+20,w)));}
    }
    let mut off=0;let old_ids=std::mem::take(&mut p.ids);let old_weights=std::mem::take(&mut p.weights);
    for (i,end) in p.ends.iter_mut().enumerate(){
        let until=*end as usize;p.ids.extend_from_slice(&old_ids[off..until]);p.weights.extend_from_slice(&old_weights[off..until]);
        for &(id,w) in &extra[i]{p.ids.push(id);p.weights.push(w);}
        *end=p.ids.len() as u32;off=until;
    }
    counts
}

// -999 is an explicit unknown mask. A negative combination label only concerns
// the remaining one-energy basic Strikes against the named target.
pub fn labels(p:&Packed,v:View)->Vec<[f32;6]>{
    let mut result=vec![]; let b=v.combat.unwrap();
    for (i,a) in p.actions.iter().enumerate(){
        let j=p.groups.len()+i;
        let mut y=[-999.;6];
        for t in p.ends[j-1] as usize..p.ends[j] as usize{
            let x=((p.weights[t]-1.)*16.).round();
            match p.ids[t]{13997=>y[1]=x/32.,13999=>y[0]=x/32.,14000=>y[3]=x,14005=>y[2]=x/5.,_=>{}}
        }
        if matches!(v.menu[a[2] as usize],DiscardPotion{..}) && !b.relics.iter().any(|(s,_)|s=="BeltBuckle"){
            y[0]=0.;y[1]=0.;y[2]=b.energy as f32/5.;y[3]=0.;
        }
        if y[1]>=0. && matches!(v.menu[a[2] as usize],PlayCard{hand_idx,..} if b.hand[hand_idx].kind=="DefendIronclad"){
            y[0]=0.;y[3]=0.;
        }
        if let PlayCard{hand_idx,target:Some(target)}=v.menu[a[2] as usize]{
            if y[0]>=0. && y[2]>=0. {
                let e=&b.enemies[target as usize];
                if e.powers.iter().all(|(s,_)|matches!(s.as_str(),"Weak"|"Frail"|"Strength")) && b.powers.iter().all(|(s,_)|matches!(s.as_str(),"Frail"|"Dexterity"|"Vulnerable")) && b.relics.iter().all(|(s,_)|matches!(s.as_str(),"BurningBlood"|"LeadPaperweight"|"LostCoffer"|"ScrollBoxes"|"FishingRod"|"PhialHolster"|"Anchor"|"LastingCandy"|"SwordOfStone")) &&
                    b.hand[hand_idx].cost==1 && b.hand[hand_idx].replay==0{
                    let mut dmg:Vec<_>=b.hand.iter().enumerate().filter(|(j,c)|*j!=hand_idx && c.kind=="StrikeIronclad" && c.cost==1 && c.replay==0 && c.affliction=="None" && c.enchantments.is_empty()).map(|(_,c)|c.damage).collect();
                    dmg.sort_unstable_by(|a,b|b.cmp(a));
                    let sum:i32=dmg.into_iter().take((b.energy-1).max(0) as usize).sum();
                    let left_block=(e.block-b.hand[hand_idx].damage).max(0);
                    let left_hp=e.hp-(y[0]*32.).round() as i32;
                    if left_hp>0{y[4]=(sum-left_block).max(0).min(left_hp) as f32/32.;y[5]=i32::from(sum>=left_block+left_hp) as f32;}
                }
            }
        }
        result.push(y);
    }
    result
}
