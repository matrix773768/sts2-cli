//! Trusted replay adapter. The policy receives a freshly randomized planning world
//! and the current public observation, never the command, a physical seed or the tape.
use serde_json::{Value as V,json};
use std::io::{BufRead,Write};
use std::time::Instant;
use spire_engine::{entity_input::{Driver,Frame},environment::{Environment,Outcome},public::Board};
use sts2_core::{run_manager::RunAction as Action, damage_trace as tr};
type Res<T>=Result<T,String>;
fn key(f:&Frame)->u64{
    let v=f.view();
    let actions=v.menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>();
    let gate=serde_json::to_vec(&(v.combat,&v.run.deck,&actions,v.masked)).unwrap();
    gate.iter().fold(14695981039346656037u64,|h,x|(h^(*x as u64)).wrapping_mul(1099511628211))
}
fn local(f:&Frame,j:usize)->Res<usize>{
    let k=j-usize::from(f.view().masked.is_some_and(|m|m<j));
    (f.native_index(k)==Some(j)).then_some(k).ok_or("illegal".to_string())
}
fn step(d:&mut Driver,f:&Frame,j:usize)->Res<Frame>{
    let k=local(f,j)?;
    d.step(f,k).map_err(|s|format!("step-{s:?}"))
}
fn observe(d:&mut Driver)->Frame{d.observe()}
fn replay(q:&V)->Res<(Driver,Frame)>{
    let mut d=Driver::new(q["seed"].as_u64().unwrap()as u32);
    let mut f=d.observe();
    for j in q["prefix"].as_array().unwrap(){f=step(&mut d,&f,j.as_u64().unwrap()as usize)?}
    if f.view().combat.is_none() || f.view().run.act>2{return Err("no-combat".into())}
    Ok((d,f))
}
fn visible(f:&Frame)->V{
    let v=f.view();
    json!({"board":v.combat,"deck":v.run.deck,"menu":v.menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>(),"mask":v.masked})
}
fn sealed(d:&Driver,f:&Frame,salt:u64)->Res<Driver>{
    let mut clean=Driver::from_environment(d.environment().paired_world(salt));
    let g=clean.observe();let a=f.view();let b=g.view();
    if a.combat!=b.combat||a.menu!=b.menu||a.masked!=b.masked||a.run.deck!=b.run.deck{return Err("blindfold-projection".into())}
    Ok(clean)
}
fn held(f:&Frame)->bool{
    let s=f.view();let b=s.combat.unwrap();
    s.run.deck.iter().any(|c|c.kind=="ExpectAFight")&&
        (s.run.deck.iter().any(|c|c.kind=="HellraiserCard")||b.potions.iter().any(|p|p=="PowerPotion"))
}
fn real(d:&mut Driver,f:&Frame,j:usize)->Res<(Frame,Vec<(i32,i32)>)>{
    tr::clear();tr::set_armed(true);let next=step(d,f,j);tr::set_armed(false);
    assert_eq!(tr::dropped(),0);
    let events=tr::take().into_iter().filter(|e|e.target_id=="rep9d_hp").map(|e|(e.hp_before,e.hp_after)).collect();
    Ok((next?,events))
}
mod pilot8;
mod tactics8;
mod plans8;
mod hands8;
mod belt8;
mod threat8;
mod sand8;
mod future8;
mod facts5;
mod online5;
mod definitions5;
mod leaf8;
fn run(q:&V)->Res<V>{
    let before=Instant::now();let (mut d,mut f)=replay(q)?;
    let restore=before.elapsed().as_nanos()as u64;
    let k=key(&f);
    let entry=json!({"act":f.view().run.act,"floor":f.view().run.floor,"enc":d.environment().encounter(),"key":k,"first":visible(&f),"held":held(&f)});
    if q["probe"]==true{return Ok(entry)}
    // Historical records remain closed. For fresh worlds, the incompatible S8
    // dispatcher is bypassed. This host links only the native rule engine.
    if held(&f)&&q["cfg"]["tree"]!=true&&!q["tape"].is_array(){return Ok(json!({"entry":entry,"gap":"held"}))}
    if let Some(id)=q["condition"].as_u64(){d=sealed(&d,&f,id)?;f=d.observe();}
    let cfg=pilot8::Cfg::parse(&q["cfg"]);
    let mut rows=Vec::<V>::new();
    let begin=Instant::now();
    let mut paid=0;let mut drinks=0;let mut discards=0;
    let mut gap="limit".to_string();
    let mut queue=std::collections::VecDeque::<(usize,Frame)>::new();
    let use_tree=q["cfg"]["tree"]==true;
    let is_analysis=q["once"]==true;
    let mut turn=0;
    for j in 0..400{
        let timer=Instant::now();
        let choice=if let Some(t)=q["tape"].as_array(){
            Ok((t[j].as_u64().unwrap()as usize,V::Null))
        }else if let Some((a,expected))=queue.pop_front(){
            let x=expected.view();let y=f.view();
            if turn!=y.combat.unwrap().turn||x.combat!=y.combat||x.menu!=y.menu||x.masked!=y.masked{
                return Ok(json!({"gap":"unexpected-projection","rows":rows,"entry":entry,"predicted":visible(&expected),"observed":visible(&f),"want":a}))
            }
            Ok((a,json!({"committed":true})))
        }else{
            let salt=q["audit_salt"].as_u64().unwrap_or(0x41f85ad9);
            let clean=sealed(&d,&f,salt)?;
            if use_tree{
                let params=if j==0&&q["first_cfg"].is_object(){&q["first_cfg"]}else{&q["cfg"]};
                let c=future8::Cfg::parse(params);
                let share=spire_engine::entity_input::frame::SHARE.with(|v|v.replace(true));
                let picked=future8::decide(&clean,&f,c);
                spire_engine::entity_input::frame::SHARE.with(|v|v.set(share));
                picked.map(|(path,diag)|{
                    turn=f.view().combat.unwrap().turn;
                    let action=path[0].0;queue.extend(path.into_iter().skip(1));(action,diag)
                })
            }else{pilot8::decide(&clean,&f,cfg)}
        };
        let ns=timer.elapsed().as_nanos()as u64;
        let (action,detail)=match choice{Err(e)=>{gap=e;break},Ok(u)=>u};
        let v=f.view();
        if action>=v.menu.len()||v.masked==Some(action){return Err("native-binding".into())}
        let op=v.menu[action];
        let b=v.combat.unwrap();
        if matches!(op,Action::DrinkPotion{..}){drinks+=1}
        if matches!(op,Action::DiscardPotion{..}){discards+=1}
        if is_analysis{return Ok(json!({"entry":entry,"ns":ns,"s":detail,"a":action}))}
        let card=match op{Action::PlayCard{hand_idx,..}=>Some(&b.hand[hand_idx]),_=>None};
        let physical=Instant::now();
        let (next,fees)=real(&mut d,&f,action)?;
        let live_ns=physical.elapsed().as_nanos()as u64;
        paid+=fees.iter().map(|&(a,b)|(a-b).max(0)).sum::<i32>();
        rows.push(json!({"k":key(&f),"a":action,"op":format!("{op:?}"),"t":b.turn,"hp":b.hp,"paid":fees,
            "ns":ns,"live":live_ns,"s":detail,"card":card,"menu":v.menu.len(),"queue":queue.len()}));
        f=next;
        if f.view().combat.is_none()||d.environment().outcome().is_some(){
            let hp=if d.environment().outcome()==Some(Outcome::Death){0}else{f.view().run.hp};
            return Ok(json!({"entry":entry,"restore_ns":restore,"wall":begin.elapsed().as_nanos()as u64,
                "hp":hp,"won":hp>0,"paid":paid,"drinks":drinks,"discards":discards,"rows":rows}))
        }
    }
    Ok(json!({"entry":entry,"gap":gap,"stop":visible(&f),"rows":rows}))
}
fn main(){
    leaf8::init();
    for key in ["CD2_SLOT","OPTIMAL_4","OPT5_CELL"]{assert!(std::env::var_os(key).is_none())}
    std::thread::Builder::new().stack_size(16<<20).spawn(||{
        for line in std::io::stdin().lock().lines(){
            let q:V=serde_json::from_str(&line.unwrap()).unwrap();
            let result=run(&q).unwrap_or_else(|s|json!({"gap":s}));
            assert!(Environment::take_assists().is_empty());
            println!("{}",result);std::io::stdout().flush().unwrap();
        }
    }).unwrap().join().unwrap()
}
