use serde_json::{json,Value};
use spire_engine::entity_input::Driver;
use std::collections::HashSet;
use std::fs;
fn main(){
    let args:Vec<_>=std::env::args().collect();
    let jobs:Vec<Value>=serde_json::from_slice(&fs::read(&args[1]).unwrap()).unwrap();
    let mut output=vec![];let mut seen=HashSet::new();
    for job in jobs{
        let seed=job["seed"].as_u64().unwrap() as u32;
        let prefix=job["prefix"].as_array().unwrap();
        let mut driver=Driver::new(seed);let mut frame=driver.observe();let mut anchors=vec![];
        for (n,step) in prefix.iter().enumerate(){
            if let Some((enc,room,3))=driver.environment().encounter(){
                if frame.view().combat.is_some_and(|b|b.choice.is_none() && b.enemies.iter().any(|e|e.hp>0)){
                    anchors.push((n,enc,room,frame.view().run.floor));
                }
            }
            let ix=step.as_u64().unwrap() as usize;
            let local=(0..frame.view().menu.len()).find(|&j|frame.native_index(j)==Some(ix)).unwrap();
            frame=driver.step(&frame,local).unwrap();
        }
        assert_eq!(driver.environment().encounter().unwrap().2,4);
        for back in [2,4,7,11,16,22]{
            if anchors.len()<back{continue}
            let (n,enc,room,floor)=anchors[anchors.len()-back];
            let sig=(seed,serde_json::to_string(&prefix[..n]).unwrap());
            if seen.insert(sig){output.push(json!({"seed":seed,"prefix":&prefix[..n],"act":3,"enc":enc,"room":room,"boss":3,"floor":floor,"source":job["id"]}));}
        }
    }
    fs::write(&args[2],serde_json::to_vec(&output).unwrap()).unwrap();
}
