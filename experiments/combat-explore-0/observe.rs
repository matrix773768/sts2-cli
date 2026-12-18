//! Passive decision-level observation on a verified native tape. No policy or RNG change.
use serde_json::{json,Value};
use spire_engine::entity_input::Driver;
use sts2_core::run_manager::RunAction;
use std::io::{self,BufRead,Write};
fn observe(j:&Value)->Value {
    let mut d=Driver::new(j["seed"].as_u64().unwrap() as u32);
    let mut frame=d.observe();
    let mut out=vec![];
    let detail=j["detail"].as_bool().unwrap_or(false);
    for (i,a) in j["tape"].as_array().unwrap().iter().enumerate(){
        let v=frame.view();
        let raw=a.as_u64().unwrap() as usize;
        let Some(idx)=(0..v.menu.len()).find(|&k|frame.native_index(k)==Some(raw)) else {
            return json!({"failure":"binding","step":i});
        };
        if let Some(b)=v.combat {
            if v.run.act==2 {
                let (_,room,_)=d.environment().encounter().unwrap();
                if matches!(room,"Elite"|"Boss"){
                    let mut cards=vec![];
                    for (k,action) in v.menu.iter().enumerate(){
                        if v.masked==Some(k){continue}
                        if let RunAction::PlayCard{hand_idx,..}=action{
                            cards.push((k,*hand_idx as usize));
                        }
                    }
                    let hand:Vec<_>=b.hand.iter().map(|c|(&c.kind,c.level,&c.card_type,c.cost)).collect();
                    let mut row=json!({"i":i,"turn":b.turn,"raw":raw,"cards":cards,"hand":hand,"power":b.powers,
                         "block":b.block,"hp":b.hp,"energy":b.energy,"bag":b.bag.iter().map(|x|x.1).sum::<usize>()+b.top.len()+b.bottom.len(),
                         "discard":b.discard.len(),"exhaust":b.exhaust.len()});
                    if detail {
                        row["name"]=json!(format!("{:?}",v.menu[raw]));
                        row["menu"]=json!(v.menu.iter().map(|x|format!("{x:?}")).collect::<Vec<_>>());
                        row["enemies"]=json!(b.enemies);
                    }
                    out.push(row);
                }
            }
        }
        frame=match d.step(&frame,idx){Ok(n)=>n,Err(e)=>return json!({"failure":format!("{e:?}"),"step":i})};
    }
    json!({"rows":out,"steps":j["tape"].as_array().unwrap().len()})
}
fn main(){
    let mut out=io::BufWriter::new(io::stdout().lock());
    for l in io::stdin().lock().lines(){
        let j:Value=serde_json::from_str(&l.unwrap()).unwrap();
        serde_json::to_writer(&mut out,&observe(&j)).unwrap();
        writeln!(out).unwrap();out.flush().unwrap();
    }
}
