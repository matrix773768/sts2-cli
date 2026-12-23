//! Reader only. One replay, no scoring or alternative action. Boundary t is before tape[t].
use serde_json::{json,Value};
use spire_engine::{entity_input::Driver,environment::{self,Outcome},outer_value};
use std::io::{self,BufRead,Write};
fn replay(j:&Value)->Value {
    let mut d=Driver::new(j["seed"].as_u64().unwrap() as u32);
    let mut frame=d.observe();
    let hands=j["hands"]==true;
    let mut entries=vec![];let mut changes=vec![];let mut rows=vec![];let mut fp=0u64;
    let mut plays=vec![];let mut last=Value::Null;
    let tape=j["tape"].as_array().unwrap();
    for t in 0..=tape.len(){
        let v=frame.view();
        let cur=json!([v.run.act,d.environment().od_visible()]);
        if cur!=last {changes.push(json!([t,cur]));last=cur;}
        if t==tape.len(){break;}
        let n=tape[t].as_u64().unwrap() as usize;
        let k=(0..v.menu.len()).find(|&k|frame.native_index(k)==Some(n)).unwrap();
        assert_ne!(v.masked,Some(n));
        let mut row=Value::Null;
        if let Some(b)=v.combat{
            if hands{plays.push(json!([t,v.run.floor,b.turn,b.hp,b.energy,b.hand,n,format!("{:?}",v.menu[n]),b.potions]));}
        }else{
            let r=v.run;
            let proj=if r.phase=="CardReward"{d.environment().card_projection(v.menu,true)}else{None};
            row=json!({"t":t,"adds":proj,"mask":v.masked,
                "actions":v.menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>(),
                "offers":{"cards":r.card_reward,"bundles":r.card_reward_bundles,"enchant":r.card_reward_enchants,
                "rewards":r.rewards,"event":r.event,"options":r.options,"rest":r.rest_options,"shop":r.shop,
                "grant":v.offers.grant,"chest":v.offers.chest,"relic":v.offers.relic,"swap":v.offers.swap,"boss_relics":r.boss_relics}});
            if hands {row["pre"]=outer_value::snapshot(&d,&frame);}
            environment::od_begin(false);
        }
        let next=d.step(&frame,k).unwrap();
        if !row.is_null(){
            if let Some(mut a)=environment::od_take(){
                a["step"]=json!(t);a["edge"]=json!(n);a["target"]=json!(d.environment().encounter());
                a["outcome"]=json!(format!("{:?}",d.environment().outcome()));entries.push(a);
            }
            if hands {row["post"]=outer_value::snapshot(&d,&next);}
            rows.push(row);
        }
        fp=fp.rotate_left(7)^n as u64;frame=next;
    }
    json!({"fp":fp,"end":outer_value::snapshot(&d,&frame),"death":d.environment().outcome()==Some(Outcome::Death),
           "entries":entries,"changes":changes,"rows":rows,"hands":plays})
}
fn main(){
    let mut o=io::BufWriter::new(io::stdout().lock());
    for line in io::stdin().lock().lines(){
        let j:Value=serde_json::from_str(&line.unwrap()).unwrap();
        let v=std::panic::catch_unwind(||replay(&j)).unwrap_or(Value::Null);
        serde_json::to_writer(&mut o,&v).unwrap();writeln!(o).unwrap();o.flush().unwrap();
    }
}
