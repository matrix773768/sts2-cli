//! Pilot: independent of master identity, legal atomic roots, stratified only by public decisions.
//! At each observation see current board, never a later offer. Reopen one decision at the new turn.
use super::*;
#[derive(Copy,Clone)]
pub struct Cfg{pub w:usize,pub n:usize,pub depth:u32,pub branch:usize,pub tag:u64}
impl Cfg{
    pub fn parse(v:&V)->Self{
        let get=|k:&str,x:u64|v[k].as_u64().unwrap_or(x);
        let a=Self{w:get("width",6)as usize,n:get("samples",2)as usize,depth:get("turns",2)as u32,
            branch:get("reopen",2)as usize,tag:get("tag",197055)};
        assert!(a.w>=2&&a.n>=1&&a.depth>=1);a
    }
}
fn incoming(b:&Board)->i32{b.enemies.iter().filter_map(|x|x.attack).map(|(a,n)|a*n as i32).sum::<i32>()}
fn priority(b:&Board,x:Action)->i32{
    use Action::*;
    let gap=(incoming(b)-b.block).max(0);
    let enemy=|k:Option<u32>|k.and_then(|i|b.enemies.get(i as usize));
    let focus=|k|enemy(k).map_or(0,|e|(60-e.hp-e.block).clamp(0,60)+e.attack.map_or(0,|(a,n)|a*n as i32));
    match x{
        EndTurn=>0,
        PlayCard{hand_idx,target}=>{
            let c=&b.hand[hand_idx];let d=c.damage.max(0);let g=c.block.max(0);
            let k=c.kind.as_str();
            let mut score=15+(c.cost==0)as i32*100;
            if c.card_type=="Attack"||d>0{
                score+=85+d.min(35)*6+focus(target)*2;
                if enemy(target).is_some_and(|e|e.hp+e.block<=d){score+=1000}
            }
            if g>0{score+=g.min(gap)*32+(gap>=4)as i32*95}
            if c.card_type=="Power"{score+=180}
            if matches!(k,"Bash"|"Thunderclap"|"CorrosiveWave"){score+=130}
            if matches!(k,"Inflame"|"Flex"|"BattleTrance"|"Offering"|"DemonForm"|"LimitBreak"|"Rage"|"DarkEmbrace"|"Corruption"){score+=224}
            if matches!(k,"PommelStrike"|"ShrugItOff"|"TrueGrit"|"Armaments"|"Headbutt"|"BurningPact"){score+=54}
            score
        }
        DrinkPotion{potion_slot,target}=>{
            let p=b.potion_slots.iter().position(|x|*x as usize==potion_slot).and_then(|j|b.potions.get(j)).map_or("",String::as_str);
            if p.contains("Smoke")||p.contains("Fairy")||p.contains("Entropic"){return -300}
            if gap>=b.hp || (b.hp<=b.max_hp/4&&gap>=5){310+focus(target)}else{-15+focus(target)/10}
        }
        CombatResolveChoice{option:Some(_)}|CombatResolveChoiceTakeFirst{count:1..}=>512,
        CombatResolveChoice{..}|CombatResolveChoiceTakeFirst{..}=>45,
        _=>-500
    }
}
fn order(f:&Frame,width:usize)->Vec<usize>{
    let v=f.view();let b=v.combat.unwrap();
    let mut ids=(0..v.menu.len()).filter(|j|Some(*j)!=v.masked).collect::<Vec<_>>();
    ids.sort_by_key(|&j|std::cmp::Reverse(priority(b,v.menu[j])));
    if width==1{ids.truncate(1);return ids}
    if ids.len()<=width{return ids}
    let mut out=Vec::new();
    for &j in &ids{
        if let Action::PlayCard{hand_idx,target}=v.menu[j]{
            if out.iter().any(|&i|matches!(v.menu[i],Action::PlayCard{hand_idx:k,target:g}if target==g&&b.hand[hand_idx]==b.hand[k])){continue}
        }
        out.push(j);
    }
    if out.len()==1{out.push(ids[1])}
    out.truncate(width);
    out
}
fn tail(b:&Board)->f64{
    let alive=b.enemies.iter().filter(|e|e.hp>0).count();
    let hp=b.enemies.iter().map(|e|e.hp.max(0)).sum::<i32>();
    let intent=(incoming(b)-b.block).max(0);
    let pow=b.powers.iter().map(|(s,n)|match s.as_str(){
        "Strength"|"Dexterity"=>*n as f64*1.55,"DemonForm"|"DarkEmbrace"|"Corruption"=>4.0,
        "Weak"|"Frail"|"Vulnerable"=>-2.0,_=>0.0}).sum::<f64>();
    let load=(hp as f64*0.255+4.2*(alive.saturating_sub(1))as f64+0.35*(intent-8).max(0)as f64-pow).max(0.);
    load+0.6*(load-b.hp as f64).max(0.)
}
#[derive(Default)]
struct Stats{edges:usize,menus:usize,rollouts:usize,opens:usize,ko:usize,death:usize,rounds:u32}
fn charge(b:&Board,x:Action)->f64{
    if matches!(x,Action::DrinkPotion{..}){if b.hp<22{1.7}else{5.5}}else if matches!(x,Action::DiscardPotion{..}){9.}else{0.}
}
fn roll(d:&Driver,f:&Frame,id:usize,ticket:u64,c:Cfg,s:&mut Stats)->Res<f64>{
    let start=f.view().combat.unwrap();let turn=start.turn;
    let mut copy=sealed(d,f,ticket)?;
    let mut g=copy.observe();
    let mut action=id;
    let mut price=0.0;let mut opened=false;
    s.rollouts+=1;
    for idx in 0..48{
        let prev=g.view();let b=prev.combat.unwrap();
        price+=charge(b,prev.menu[action]);
        g=step(&mut copy,&g,action)?;s.edges+=1;
        if g.view().combat.is_none()||copy.environment().outcome().is_some(){
            if copy.environment().outcome()==Some(Outcome::Death){
                s.death+=1;return Ok(price+start.hp as f64+150.)
            }
            s.ko+=1;
            return Ok(price+(start.hp-g.view().run.hp)as f64)
        }
        let now=g.view().combat.unwrap();let t=now.turn.saturating_sub(turn);
        s.rounds=s.rounds.max(t);
        if t>=c.depth || idx==47{return Ok(price+(start.hp-now.hp)as f64+tail(now))}
        s.menus+=1;
        if !opened && t>0 && c.branch>=2{
            let ids=order(&g,c.branch);opened=true;
            if ids.len()>1{s.opens+=1}
            let mut best=(f64::INFINITY,0);
            for j in ids{
                let val=roll(&copy,&g,j,c.tag^0xb4c36ddf,Cfg{depth:1,branch:0,..c},s)?;
                if val<best.0{best=(val,j)}
            }
            if !best.0.is_finite(){return Err("no-continuation".into())}
            action=best.1;
        }else{
            action=*order(&g,1).first().ok_or("no-legal")?;
        }
    }
    unreachable!()
}
pub fn decide(d:&Driver,f:&Frame,c:Cfg)->Res<(usize,V)>{
    let ids=order(f,c.w);
    if ids.is_empty(){return Err("empty".into())}
    if ids.len()==1{return Ok((ids[0],json!({"forced":true})))}
    let mut stats=Stats::default();
    let mut q=Vec::new();let mut selected=(f64::INFINITY,0);
    for &i in &ids{
        let mut total=0.;
        for j in 0..c.n{
            let ticket=c.tag^(j as u64+1).wrapping_mul(0x9e3779b97f4a7c15);
            total+=roll(d,f,i,ticket,c,&mut stats)?;
        }
        let avg=total/c.n as f64;
        if avg<selected.0{selected=(avg,i)}
        q.push((i,avg));
    }
    Ok((selected.1,json!({"q":q,"edges":stats.edges,"menus":stats.menus,"rolls":stats.rollouts,
        "opened":stats.opens,"ko":stats.ko,"died":stats.death,"reached":stats.rounds})))
}
