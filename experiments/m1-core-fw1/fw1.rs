#[path="fw1_features.inc"] mod features;
use rand::{rngs::StdRng,Rng,SeedableRng};
use serde::Deserialize;
use serde_json::{json,Value};
use spire_engine::{environment::{Environment,Outcome},inference::{Lightweight,Model}};
use std::{io::{BufWriter,Write},fs::File,time::Instant,collections::BTreeMap};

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
struct Job {seed:u32, rng:u64,task:String,prefix:Vec<usize>,mode:String}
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
    let status=loop {
        if let Some(end)=env.outcome(){break format!("{end:?}");}
        if acts.len()>=2500 {break "Truncated".into();}
        if o.menu.is_empty(){break "EmptyMenu".into();}
        let combat=o.combat.is_some();
        if combat && !inside {
            let room=o.run.route.last().and_then(|c|o.run.map.iter().find(|p|&p.0==c)).map_or("",|x|x.1.as_str());
            boss=room=="Boss";
            if boss {boss_seen.push(o.run.act);}
            roots.push(json!([acts.len(),o.run.floor,o.run.act,room]));
        }
        let (s,a)=features::encode(&o);
        let prior=Lightweight.batch(&[&o]).pop().unwrap().logits;
        let max=prior.iter().copied().fold(f32::NEG_INFINITY,f32::max);
        let prior:Vec<_>=prior.iter().map(|p|(p-max).clamp(-18.,0.)).collect();
        let (logits,value)=net.forward(&s,&a,&prior,practice);
        let best=(0..a.len()).reduce(|i,j|if logits[j]>logits[i]{j}else{i}).unwrap();
        let weights:Vec<_>=logits.iter().map(|v|(v-logits[best]).exp()).collect();
        let sum:f32=weights.iter().sum();
        let idx=if train || job.mode=="stochastic" || job.mode=="trace-sample" {
            let mut u=rng.gen::<f32>()*sum;
            weights.iter().position(|p|{u-=p;u<0.}).unwrap_or(best)
        }else{best};
        if job.mode.starts_with("trace"){trace.push(json!({"run":o.run,"board":o.combat,"menu":o.menu,"index":idx}));}
        *counts.entry(o.run.phase.clone()).or_insert(0usize)+=1;
        if let Err(e)=env.step(&o,idx){break format!("{e:?}");}
        acts.push(idx);
        inside=combat;
        o=env.observe();
        let battle_won=combat && o.combat.is_none() && !matches!(env.outcome(),Some(Outcome::Death));
        let mut reward=0f32;
        if o.run.floor>high_floor {reward+=0.002*(o.run.floor-high_floor) as f32; high_floor=o.run.floor;}
        if battle_won && boss {boss_pass.push(high_act);if high_act<3 {reward+=0.05;} boss=false;}
        high_act=high_act.max(o.run.act);
        if matches!(env.outcome(),Some(Outcome::Victory)){reward+=1.;}
        if practice {reward=if battle_won{1.+0.5*o.run.hp as f32/o.run.max_hp.max(1) as f32}else{0.};}
        if train {
            u16w(&mut rows,s.len());u16w(&mut rows,a.len());u16w(&mut rows,idx);
            for f in [(weights[idx]/sum).ln(),value,reward]{rows.extend(f.to_le_bytes());}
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

