#[path="fw4_features.inc"] mod features;
use rand::{rngs::StdRng,Rng,SeedableRng};
use serde::Deserialize;
use serde_json::{json,Value};
use spire_engine::{environment::{Environment,Outcome},inference::{Lightweight,Model}};
use std::{io::{BufWriter,Write},fs::File,time::Instant,collections::BTreeMap};

#[path="fw4_rest.inc"] mod rest;
use spire_engine::environment::Menu;
use sts2_core::run_manager::RunAction;
const H:usize=40;
struct Net(Vec<f32>);
impl Net {
    fn pool(&self,tokens:&[u16])->[f32;H]{
        let mut y=[0.;H];
        for t in tokens {for (j,out) in y.iter_mut().enumerate(){*out+=self.0[*t as usize*H+j];}}
        for x in &mut y{*x/= (tokens.len() as f32).sqrt();} y
    }
    fn forward(&self,s:&[u16],a:&[Vec<u16>],prior:&[f32],practice:bool)->(Vec<f32>,f32){
        let mut h=self.pool(s);
        for x in &mut h{*x=x.tanh();}
        let tail=&self.0[8192*H..];
        let scores=a.iter().zip(prior).map(|(row,p)|self.pool(row).iter().enumerate().map(|(j,x)|x*(h[j]+tail[j])).sum::<f32>()+tail[3*H]*p).collect();
        let offset=if practice {2*H}else{H};
        (scores,h.iter().zip(&tail[offset..offset+H]).map(|(x,y)|x*y).sum())
    }
}
#[derive(Deserialize)]
struct Job {seed:u32, rng:u64,task:String,prefix:Vec<usize>,mode:String, #[serde(default)] contract:String, #[serde(default)] audit:bool}
fn u16w(w:&mut Vec<u8>,n:usize){w.extend(u16::try_from(n).unwrap().to_le_bytes());}
fn episode(net:&Net,job:&Job,output:&mut BufWriter<File>)->Value{
    let mut env=Environment::new(job.seed);
    for &i in &job.prefix {let o=env.observe();env.step(&o,i).expect("restore prefix");}
    let mut rng=StdRng::seed_from_u64(job.rng);
    let mut acts=vec![];
    let mut roots=vec![];
    let mut trace=vec![];
    let mut counts=BTreeMap::new();
    let mut boss_seen=vec![];let mut boss_pass=vec![];
    let train=job.mode=="sample";let practice=job.task=="C";
    let mut rows=vec![];let mut inside=false;
    let mut o=env.observe();
    let mut high_floor=o.run.floor;
    let mut high_act=o.run.act;
    let mut boss=false;
    let start=Instant::now();
    assert!(matches!(job.contract.as_str(),""|"legacy"|"repair"|"watch"));
    let repair=job.contract=="repair";
    let mut nav=rest::Navigation::default();
    let (mut masked,mut preferred_cancel,mut battles,mut won)=(0usize,0usize,0usize,0usize);
    let mut no_effect=BTreeMap::<String,usize>::new();
    let mut audit_steps=Vec::new();
    let status=loop {
        if let Some(end)=env.outcome(){break format!("{end:?}");}
        if (repair || job.contract=="watch") && nav.repeat_streak>=4 {break "PolicyNavigationLoop".into();}
        if acts.len()>=2500 {break "Truncated".into();}
        if o.menu.is_empty(){break "EmptyMenu".into();}
        let combat=o.combat.is_some();
        if combat && !inside {
            let room=o.run.route.last().and_then(|c|o.run.map.iter().find(|p|&p.0==c)).map_or("",|x|x.1.as_str());
            boss=room=="Boss";
            if boss {boss_seen.push(o.run.act);}
            roots.push(json!([acts.len(),o.run.floor,o.run.act,room]));
        }
        if combat && !inside {battles+=1;}
        let Menu::Run(bindings)=&o.bindings else {unreachable!()};
        let targets=if repair || job.audit {
            bindings.iter().map(|a|env.offered_deck_index(a)).collect()
        } else {Vec::new()};
        let (s,full_actions)=features::encode(&o,repair.then_some(targets.as_slice()));
        let prior=Lightweight.batch(&[&o]).pop().unwrap().logits;
        let raw_prior=&prior;
        let max=prior.iter().copied().fold(f32::NEG_INFINITY,f32::max);
        let prior:Vec<_>=prior.iter().map(|p|(p-max).clamp(-18.,0.)).collect();
        let block=repair && nav.mask_cancel(&o);
        let indices:Vec<usize>=(0..bindings.len()).filter(|&i| !(block && matches!(bindings[i],RunAction::ConfirmDeckSelection))).collect();
        if block {
            assert!(indices.len()+1==bindings.len() && !indices.is_empty());
            masked+=1;
            let (l,_)=net.forward(&s,&full_actions,&prior,practice);
            let best=(0..l.len()).reduce(|i,j| if l[j]>l[i]{j}else{i}).unwrap();
            preferred_cancel+=usize::from(matches!(bindings[best],RunAction::ConfirmDeckSelection));
        }
        let a:Vec<_>=if block {indices.iter().map(|&i|full_actions[i].clone()).collect()} else {full_actions};
        let prior:Vec<_>=if block {indices.iter().map(|&i|prior[i]).collect()} else {prior};
        let (logits,value)=net.forward(&s,&a,&prior,practice);
        let best=(0..a.len()).reduce(|i,j|if logits[j]>logits[i]{j}else{i}).unwrap();
        let weights:Vec<_>=logits.iter().map(|v|(v-logits[best]).exp()).collect();
        let sum:f32=weights.iter().sum();
        let idx=if train || job.mode=="stochastic" || job.mode=="trace-sample" {
            let mut u=rng.gen::<f32>()*sum;
            weights.iter().position(|p|{u-=p;u<0.}).unwrap_or(best)
        }else{best};
        let actor_idx=idx;
        let idx=indices[actor_idx];
        let native_action=bindings[idx];
        let record=job.audit && o.run.phase=="RestSite" && audit_steps.len()<32;
        let mut evidence=if record {json!({"step":acts.len(),"before":o.run,"legal":o.menu,
            "targets":targets,"policy_to_engine":indices,"raw_prior":raw_prior,
            "centered_prior":prior,"logits":logits,"probability":weights.iter().map(|x|x/sum).collect::<Vec<_>>(),
            "chosen":idx,"chosen_actor":actor_idx,"masked":block})}else{Value::Null};
        if job.mode.starts_with("trace"){trace.push(json!({"run":o.run,"board":o.combat,"menu":o.menu,"index":idx}));}
        *counts.entry(o.run.phase.clone()).or_insert(0usize)+=1;
        if let Err(e)=env.step(&o,idx){break format!("{e:?}");}
        acts.push(idx);
        inside=combat;
        let next=env.observe();
        if o.run.phase=="RestSite" || nav.repeat_streak>0 {
            nav.observe(&o,native_action,&next,env.empty_rest_cancel());
        }
        if !combat && o.run==next.run && o.menu==next.menu {
            *no_effect.entry(o.menu[idx].clone()).or_default()+=1;
        }
        if record {
            evidence["after"]=json!(next.run);
            evidence["next_menu"]=json!(next.menu);
            evidence["certified_returns"]=json!(nav.cycles);
            audit_steps.push(evidence);
        }
        o=next;
        let battle_won=combat && o.combat.is_none() && !matches!(env.outcome(),Some(Outcome::Death));
        won+=usize::from(battle_won);
        let mut reward=0f32;
        if o.run.floor>high_floor {reward+=0.002*(o.run.floor-high_floor) as f32; high_floor=o.run.floor;}
        if battle_won && boss {boss_pass.push(high_act);if high_act<3 {reward+=0.05;} boss=false;}
        high_act=high_act.max(o.run.act);
        if matches!(env.outcome(),Some(Outcome::Victory)){reward+=1.;}
        if practice {reward=if battle_won{1.+0.5*o.run.hp as f32/o.run.max_hp.max(1) as f32}else{0.};}
        if train {
            u16w(&mut rows,s.len());u16w(&mut rows,a.len());u16w(&mut rows,actor_idx);
            for f in [(weights[actor_idx]/sum).ln(),value,reward]{rows.extend(f.to_le_bytes());}
            for t in s {rows.extend(t.to_le_bytes());}
            for (opts,p) in a.iter().zip(prior){u16w(&mut rows,opts.len());rows.extend(p.to_le_bytes());for t in opts{rows.extend(t.to_le_bytes());}}
        }
        if practice && battle_won{break "BattleVictory".into();}
    };
    let valid=matches!(status.as_str(),"Death"|"Victory"|"BattleVictory");
    if train && valid && !acts.is_empty(){
        output.write_all(&(acts.len() as u32).to_le_bytes()).unwrap();
        output.write_all(&[practice as u8]).unwrap();output.write_all(&rows).unwrap();
    }
    json!({"seed":job.seed,"rng":job.rng,"task":job.task,"prefix_len":job.prefix.len(),"status":status,
        "contract":job.contract,"cycles":nav.cycles,"masked":masked,"preferred_cancel":preferred_cancel,
        "audit":audit_steps,"public_no_change":no_effect,"battles":battles,"battles_won":won,
        "actions":acts,"roots":roots,"trace":trace,"counts":counts,"boss_seen":boss_seen,"boss_pass":boss_pass,
        "floor":high_floor,"act":high_act,"end":o.run,"worker_s":start.elapsed().as_secs_f64()})
}
fn main(){
    let args:Vec<_>=std::env::args().collect();
    let net=Net(std::fs::read(&args[1]).unwrap().chunks_exact(4).map(|x|f32::from_le_bytes(x.try_into().unwrap())).collect());
    assert_eq!(net.0.len(),8192*H+3*H+1);
    let jobs:Vec<Job>=serde_json::from_reader(File::open(&args[2]).unwrap()).unwrap();
    let mut out=BufWriter::new(File::create(&args[3]).unwrap());
    for job in jobs {
        let result=std::panic::catch_unwind(std::panic::AssertUnwindSafe(||episode(&net,&job,&mut out)));
        println!("{}",result.unwrap_or_else(|_|json!({"status":"EnginePanic","task":job.task,"seed":job.seed,"rng":job.rng,"actions":[]})));
    }
}
