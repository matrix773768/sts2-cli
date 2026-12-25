use super::*;
use std::io::{BufRead,Write};
use sts2_core::damage_trace as tr;
use sts2_core::run_manager::RunAction;
use spire_engine::environment::Environment;
use spire_engine::entity_input::Frame;
fn seed_card(k:&str)->u8{match k{"StrikeIronclad"=>0,"DefendIronclad"=>1,_=>2}}
fn begin(s:u32)->(Driver,Frame){let mut d=Driver::from_environment(Environment::optimal(s));let f=d.observe();(d,f)}
fn view(d:&Driver,f:&Frame)->Value{
    let r=d.environment().cd_native();let v=f.view();
    let b=if let Some(b)=v.combat{b}else{return json!({"settled":r.run_state.current_hp,"phase":format!("{:?}",r.phase())})};
    let menu:Vec<_>=v.menu.iter().map(|a|match *a{
        RunAction::EndTurn=>json!("E"),
        RunAction::PlayCard{hand_idx,target}=>json!(format!("{}{}",match b.hand[hand_idx].kind.as_str(){
         "StrikeIronclad"|"DefendIronclad"|"Bash"=>match (seed_card(&b.hand[hand_idx].kind),b.hand[hand_idx].level>0){(0,false)=>"S",(1,false)=>"D",(2,false)=>"B",_=>"A"},
         "Bludgeon"=>"H","IronWave"=>"I","PommelStrike"=>"P","ShrugItOff"=>"R","Inflame"=>"F","Impervious"=>"V",x=>x},target.map_or(String::new(),|z|z.to_string()))),
        _=>json!(format!("{a:?}"))}).collect();
    json!({"board":b,"menu":menu,"full":format!("{:?}",v.menu),"deck":v.run.deck,"enc":d.environment().encounter()})
}
pub fn run(){
    let mut state=None;
    for line in std::io::stdin().lock().lines(){
        let q:Value=serde_json::from_str(&line.unwrap()).unwrap();
        if let Some(s)=q["seed"].as_u64(){state=Some(begin(s as u32))}
        let (d,f)=state.as_mut().unwrap();
        let mut log=vec![];
        if q["init"]==true{log.push(view(d,f))}
        if let Some(actions)=q["actions"].as_array(){
            for a in actions{
                let k=if let Some(x)=a.as_u64(){x as usize}else{view(d,f)["menu"].as_array().unwrap().iter().position(|x|x==a).unwrap()};
                tr::clear();tr::set_armed(true);
                let after=d.step(f,k);tr::set_armed(false);assert_eq!(tr::dropped(),0);
                let events:Vec<_>=tr::take().iter().filter(|e|e.target_id=="rep9d_hp").map(|e|json!([e.hp_before,e.hp_after])).collect();
                if let Ok(y)=after{*f=y;let mut v=view(d,f);v["paid"]=json!(events);v["index"]=json!(k);log.push(v)}
                else{log.push(json!({"stop":format!("{:?}",after.err()),"paid":events}));break}
            }
        }
        println!("{}",json!(log));std::io::stdout().flush().unwrap();
    }
}
