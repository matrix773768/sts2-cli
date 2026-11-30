use serde::Deserialize;
use serde_json::json;
use spire_engine::environment::{Environment, Menu, Observation};
use sts2_core::run_manager::RunAction;
use std::{env, fs};

#[derive(Deserialize)]
struct Case {seed:u32, actions:Vec<usize>, option:String, branch:Vec<String>}
fn facts(e:&Environment,o:&Observation)->serde_json::Value {
    let Menu::Run(m)=&o.bindings else {unreachable!()};
    json!({"run":o.run,"menu":o.menu,"targets":m.iter().map(|a|e.offered_deck_index(a)).collect::<Vec<_>>(),
           "empty_cancel":e.empty_rest_cancel()})
}
fn main(){
    let cases:Vec<Case>=serde_json::from_slice(&fs::read(env::args().nth(1).unwrap()).unwrap()).unwrap();
    for c in cases {
        let mut e=Environment::new(c.seed);
        let mut steps=Vec::new();
        for (p,&idx) in c.actions.iter().enumerate(){
            let o=e.observe();
            let Menu::Run(m)=&o.bindings else {unreachable!()};
            let open=m.iter().position(|a|match a {
                RunAction::RestOption{idx}=>o.run.rest_options[*idx].starts_with(&c.option),
                _=>false,
            });
            if let Some(i)=open {
                let before=facts(&e,&o);
                e.step(&o,i).unwrap();
                steps.push(json!({"before":before,"index":i,"after":facts(&e,&e.observe())}));
                for label in &c.branch {
                    let current=e.observe();
                    let index=if label=="reopen" {i} else {current.menu.iter().position(|v|v==label).unwrap()};
                    let before=facts(&e,&current);
                    e.step(&current,index).unwrap();
                    steps.push(json!({"before":before,"index":index,"after":facts(&e,&e.observe())}));
                }
                println!("{}",json!({"seed":c.seed,"prefix":&c.actions[..p],"steps":steps}));
                break;
            }
            if e.step(&o,idx).is_err(){break;}
        }
    }
}
