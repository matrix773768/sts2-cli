//! Independent verification service. Each child is pinned to ONE role and proof version.
//! No producer snapshots. Only native action indices cross this boundary.
use serde_json::{Value,json};
use spire_engine::{entity_input::{Driver,View,Frame},environment::Outcome,outer_value};
use std::{io::{self,BufRead,Write},cell::{Cell,RefCell},time::Instant,collections::HashMap};
use sts2_core::run_manager::RunAction::{self,*};
mod paired;
mod act2_evidence;
include!("act2_tape.rs");

thread_local! {
 static BOUNDARIES: RefCell<Vec<Value>>=const{RefCell::new(Vec::new())};
 static STEPS: Cell<u64>=const{Cell::new(0)};
 static NEWS: Cell<u64>=const{Cell::new(0)};
 static INIT_NS: Cell<u64>=const{Cell::new(0)};
}
fn observe_c(s:&sts2_core::CombatState,m:i32,_:bool){
    if m == -12 {BOUNDARIES.with(|b|b.borrow_mut().push(json!(spire_engine::public::boundary_board(s))));}
}
fn physical_step(){STEPS.with(|x|x.set(x.get()+1));}
fn new_world(seed:u32)->Driver{
    let t=Instant::now();
    let d=Driver::new(seed);
    NEWS.with(|x|x.set(x.get()+1));
    INIT_NS.with(|x|x.set(x.get()+t.elapsed().as_nanos() as u64));
    d
}
fn hp(v:View)->i32 {v.combat.map_or(v.run.hp,|b|b.hp)}
fn maxhp(v:View)->i32 {v.combat.map_or(v.run.max_hp,|b|b.max_hp)}
fn resources(v:View)->Value {json!([maxhp(v),v.run.gold,v.run.relics,v.run.potions])}
fn local(f:&Frame,a:&Value)->usize{
    let raw=usize::try_from(a.as_u64().unwrap()).unwrap();
    (0..f.view().menu.len()).find(|&k|f.native_index(k)==Some(raw)).expect("illegal action")
}
fn seed(j:&Value)->u32 {j["seed"].as_u64().unwrap().try_into().unwrap()}
#[derive(Default)]
struct Cache{
    roots:Vec<(u32,Vec<Value>,Driver)>,
    conditional:HashMap<u64,Driver>,
    last:Option<(u32,Vec<Value>)>,
}
#[derive(Default)]
struct Stats {
    hits:u64, cloned:u64, clone_ns:u64, prefix:u64, prefix_ns:u64,
    branches:u64, sampled:u64, builds:u64, resample_ns:u64, body_ns:u64,
}
impl Stats {
    fn copy(&mut self,d:&Driver)->Driver {
        let t=Instant::now();
        let r=d.clone();self.cloned+=1;self.clone_ns+=t.elapsed().as_nanos() as u64;
        r
    }
}
impl Cache{
    fn enter(&mut self,j:&Value,s:&mut Stats,old:bool,train:bool)->(Driver,Frame){
        let id=seed(j);
        let tape=j["prefix"].as_array().unwrap();
        let eligible=!old || j["chance_first_c"]==true;
        let saved=self.roots.iter().rev().filter(|(i,p,_)|eligible && *i==id && tape.starts_with(p)).max_by_key(|(_,p,_)|p.len());
        let offset=saved.map_or(0,|(_,p,_)|p.len());
        let mut d=match saved {Some((_,_,v))=>{s.hits+=1;s.copy(v)},None=>new_world(id)};
        let mut f=d.observe();
        let t=Instant::now();
        for a in &tape[offset..] {
            let ix=local(&f,a);physical_step();
            f=d.step(&f,ix).expect("natural prefix");
            s.prefix+=1;
        }
        s.prefix_ns+=t.elapsed().as_nanos() as u64;
        if !train || !tape.is_empty(){
            assert_eq!(f.view().run.act as u64,j["act"].as_u64().unwrap());
            if let Some(x)=j["floor"].as_i64(){assert_eq!(f.view().run.floor as i64,x);}
            let (enc,room,boss)=d.environment().encounter().unwrap();
            assert_eq!(Some(enc),j["enc"].as_str());
            if train || j["audit_root"]==true || j["measure_prefix"]==true {
                assert_eq!(Some(room),j["room"].as_str());
                assert_eq!(Some(boss as u64),j["boss"].as_u64());
            }
            assert!(f.view().combat.is_some() && d.environment().outcome().is_none());
        }
        let same=eligible && self.last.as_ref().is_some_and(|(i,p)|*i==id && p==tape);
        if !same {
            self.conditional.clear();self.last=None;
            if old || self.roots.last().is_some_and(|r|r.0!=id){self.roots.clear();}
            if eligible {
                if self.roots.len()==24 {self.roots.remove(0);}
                self.last=Some((id,tape.clone()));
                self.roots.push((id,tape.clone(),s.copy(&d)));
            }
        }
        if !train{
            assert!(j["eval"]==true && j["task"]=="C" && j["pct"].as_i64().unwrap_or(0)==0);
            for k in ["sample","search","assist","future_history"] {assert!(j[k]!=true);}
            for k in ["outer_query","paired_scramble_first","ov_transcript","outer_inspect"] {assert!(j[k].is_null());}
            if !j["paired_sample"].is_null(){
                let key=j["paired_sample"].as_u64().unwrap();
                s.sampled+=1;
                let t=Instant::now();
                let mut private=if old{Some(d.environment().clone())}else{None};
                d=if let Some(r)=self.conditional.get(&key){s.copy(r)}else{
                    let v=Driver::from_environment(private.take().unwrap_or_else(||d.environment().clone()).paired_world(key));
                    s.builds+=1;
                    if eligible{self.conditional.insert(key,s.copy(&v));}
                    v
                };
                let next=d.observe();
                assert_eq!(f.view().combat,next.view().combat);
                assert_eq!(f.view().menu,next.view().menu);
                f=next;
                s.resample_ns+=t.elapsed().as_nanos() as u64;
            }
        }
        (d,f)
    }
}
// TRAIN: complete actual suffix with entry, outside, resource, pre-draw and milestone witnesses.
fn trace(mut d:Driver,mut frame:Frame,tape:&[Value])->Value{
    let mut prev=None;
    let mut fights=Vec::new();
    let mut f=Value::Null;
    let mut fp=0u64;
    let mut outside=vec![];
    let mut marks=act2_evidence::Milestones::default();
    for (i,a) in tape.iter().enumerate(){
        assert!(d.environment().outcome().is_none());
        let raw=a.as_u64().unwrap() as usize;
        let legal=local(&frame,a);
        let v=frame.view();
        let before=d.environment().encounter();
        let floor=v.run.floor;
        let fight=v.combat.map(|_|(floor,before));
        let pre=if fight.is_none() {Some(json!({"step":i,"pre":outer_value::snapshot(&d,&frame),
            "mask":v.masked,"menu":v.menu.iter().map(|x|format!("{x:?}")).collect::<Vec<_>>()}))}else{None};
        if fight.is_some() && prev!=fight{
            assert!(f.is_null());
            let (enc,room,boss)=fight.unwrap().1.unwrap();
            f=json!({"floor":floor,"enc":enc,"room":room,"boss":boss,"entry_step":i,
                "permanent":outer_value::snapshot(&d,&frame),"deck":v.run.deck,
                "before":resources(v),"entry":hp(v),"actions":[],"potions":0,"cs":[]});
        }
        if fight.is_some(){
            let name=format!("{:?}",v.menu[raw]);
            if name.starts_with("DrinkPotion"){f["potions"]=json!(f["potions"].as_u64().unwrap()+1);}
            f["actions"].as_array_mut().unwrap().push(json!([i,raw,name]));
            sts2_core::combat_loop::REP9B_PRE_DRAW.with(|tap|tap.set(Some(observe_c)));
        }
        physical_step();
        let next=d.step(&frame,legal);
        sts2_core::combat_loop::REP9B_PRE_DRAW.with(|tap|tap.set(None));
        let next=next.expect("actual tape");
        if let Some(mut v)=pre {v["post"]=outer_value::snapshot(&d,&next);outside.push(v);}
        BOUNDARIES.with(|b|for board in b.borrow_mut().drain(..){
            f["cs"].as_array_mut().unwrap().push(json!([i,board]));
        });
        fp=fp.rotate_left(7)^raw as u64;
        let v=next.view();
        let death=d.environment().outcome()==Some(Outcome::Death);
        let changed=before!=d.environment().encounter() || floor!=v.run.floor;
        let boss=if changed && !death {before.map_or(0,|q|q.2)} else {0};
        if boss!=0 || v.run.act==2{marks.record(&d,&next,i+1,boss);}
        let after=v.combat.map(|_|(v.run.floor,d.environment().encounter()));
        if fight.is_some() && (fight!=after || d.environment().outcome().is_some()) {
            f["after"]=resources(v);
            f["hp"]=json!(if death {0}else{hp(v)});
            f["win"]=json!(!death);
            fights.push(f.take());
        }
        frame=next;
        prev=fight;
    }
    assert!(f.is_null());
    json!({"hash":fp,"settled":fights,"steps":tape.len(),"outside":outside,
           "milestones":marks.value(),"death":d.environment().outcome()==Some(Outcome::Death),
           "end":outer_value::snapshot(&d,&frame)})
}
fn main(){
    let role=std::env::args().nth(1).unwrap();
    let old=role=="meter";
    let mut c=Cache::default();
    let mut out=io::BufWriter::new(io::stdout().lock());
    for l in io::stdin().lock().lines(){
        let line=l.unwrap();
        let t=Instant::now();
        let jobs:Value=serde_json::from_str(&line).unwrap();
        let mut s=Stats::default();
        if old {c=Cache::default();}
        let js=jobs.as_array().unwrap();
        assert!(!js.is_empty());
        let rows=match role.as_str(){
            "act"=>audit_worlds(&jobs),
            _=>Value::Array(js.iter().map(|j|match role.as_str(){
                "boundary"=>act2_evidence::replay(seed(j),j["tape"].as_array().unwrap()),
                "outer"=>{
                    let v=outer_value::transcript(new_world(seed(j)),j["ov_transcript"].as_array().unwrap())
                        .unwrap_or_else(|e|json!({"status":"Unresolved","reason":e}));
                    json!({"ov_transcript":v,"search_log":[]})
                },
                "train"=>{
                    let (d,f)=c.enter(j,&mut s,false,true);
                    let time=Instant::now();
                    let result=trace(d,f,j["tape"].as_array().unwrap());
                    s.body_ns+=time.elapsed().as_nanos() as u64;result
                },
                "paired"|"meter"=>{
                    let (mut d,f)=c.enter(j,&mut s,old,false);
                    s.branches+=1;
                    let time=Instant::now();
                    let result=paired::verify(&mut d,f,j["paired_audit"].as_array().unwrap(),j["chance_first_c"]==true);
                    s.body_ns+=time.elapsed().as_nanos() as u64;result
                },
                _=>panic!("unknown role")
            }).collect())
        };
        let buf=serde_json::to_vec(&rows).unwrap();
        let meta=json!({"requests":js.len(),"create":NEWS.with(|x|x.replace(0)),"init_ns":INIT_NS.with(|x|x.replace(0)),
            "hit":s.hits,"clone":s.cloned,"clone_ns":s.clone_ns,"prefix":s.prefix,"prefix_ns":s.prefix_ns,
            "paired":s.branches,"sampled":s.sampled,"build":s.builds,"condition_ns":s.resample_ns,
            "body_ns":s.body_ns,"steps":STEPS.with(|x|x.replace(0)),"native_ns":t.elapsed().as_nanos() as u64});
        serde_json::to_writer(&mut out,&meta).unwrap();out.write_all(b"\t").unwrap();
        out.write_all(&buf).unwrap();out.write_all(b"\n").unwrap();out.flush().unwrap();
    }
}
