use rand::{rngs::StdRng,Rng,SeedableRng};
use serde::Deserialize;
use serde_json::{json,Value};
use spire_engine::{capacity::{input::Input,model::{Net as Bnet,Session}},cross_zone::graph::{Graph,Rules},
 entity_input::{Assets,Driver,Encoder,Frame,Kind,View,atom_text},entity_network::prepare::{Features,prepare},
 environment::{Menu,Outcome},inference::{Lightweight,Model}};
use sts2_core::run_manager::RunAction::{self,*};
use std::{fs,io::{self,BufRead},path::Path};
#[path="fw4_features.inc"] mod features;
mod fw {include!("fnet.inc"); pub(super) struct Frozen(Net);
impl Frozen { pub fn load(v:Vec<f32>)->Self { assert_eq!(v.len(),8192*H+3*H+1);Self(Net(v)) }
pub fn scores(&self,s:&[u16],a:&[Vec<u16>],p:&[f32])->(Vec<f32>,f32){self.0.forward(s,a,p,false)} }}
#[path="early_reward.rs"] mod early_reward;

#[derive(Deserialize)]
struct Job {seed:u32,rng:u64,arm:String,#[serde(default)] sample:bool,#[serde(default)] prefix:Vec<usize>,
 forced:Option<usize>,#[serde(default)] fight:bool,#[serde(default)] audit:bool,#[serde(default)] compact:bool}
fn physical(f:&Frame)->Vec<usize>{(0..f.view().menu.len()-usize::from(f.view().masked.is_some())).map(|i|f.native_index(i).unwrap()).collect()}
fn best(a:&[f32])->usize{(0..a.len()).reduce(|i,j|if a[j]>a[i]{j}else{i}).unwrap()}
fn gold(v:View)->Option<usize>{v.run.rewards.iter().find(|r|r.1.strip_prefix("Gold/").and_then(|x|x.parse::<i32>().ok()).is_some_and(|n|n>0)).map(|r|r.0)}
fn blood(v:View,a:RunAction)->bool{
 let (kinds,slots)=v.combat.map_or((&v.run.potions,&v.run.potion_slots),|b|(&b.potions,&b.potion_slots));
 let slot=match a {DrinkPotion{potion_slot,..}|UsePotionOutOfCombat{potion_slot}=>potion_slot,_=>return false};
 slots.iter().position(|s|*s as usize==slot).is_some_and(|i|kinds[i]=="BloodPotion")
}
fn hp(v:View)->i32 {v.combat.map_or(v.run.hp,|b|b.hp)}
fn maxhp(v:View)->i32 {v.combat.map_or(v.run.max_hp,|b|b.max_hp)}
fn belt(v:View)->usize {v.combat.map_or(v.run.potions.len(),|b|b.potions.len())}
fn category(v:View)->Vec<&'static str>{
 let mut tags=vec![];
 if gold(v).is_some(){tags.push("gold")}
 if v.run.rest_options.iter().any(|s|s=="Rest") && v.run.rest_options.iter().any(|s|s.contains("Smith")&&s.contains("true")) {tags.push("rest")}
 if v.menu.contains(&PickCardReward{idx:None}) && v.menu.iter().any(|m|matches!(m,PickCardReward{idx:Some(_)})){tags.push("card")}
 if v.menu.iter().any(|m|matches!(m,ShopBuyCard{..}|ShopBuyRelic{..}|ShopBuyPotion{..})){tags.push("shop")}
 if v.menu.iter().any(|&a|blood(v,a)){tags.push("blood")}
 tags
}
// Immediate free gold, only for audited relic sets without gold hooks. No future-state query.
fn correct(v:View,a:RunAction)->Option<RunAction>{
 let idx=gold(v)?;
 if v.run.relics.iter().any(|(r,_)|matches!(r.as_str(),"Ectoplasm"|"DragonFruit"|"BowlerHat")){return None;}
 if a==(SkipReward{idx}) || (a==ProceedRewards && v.run.rewards.len()==1) {Some(TakeReward{idx})} else {None}
}
fn episode(j:&Job,a:&Assets,features:&Features,b:&Bnet,f:&fw::Frozen)->Value{
 let mut d=Driver::new(j.seed);let mut frame=d.observe();
 for id in &j.prefix {let ix=physical(&frame).iter().position(|x|x==id).expect("root physical binding");frame=d.step(&frame,ix).expect("natural prefix");}
 let mut rng=StdRng::seed_from_u64(j.rng);let mut enc=Encoder::default();let mut session=Session::new(b);
 let mut steps=vec![];let mut fights=vec![];let mut diag=vec![];let mut changes=vec![];let mut passed=vec![];
 let mut seen=vec![];let mut root=Value::Null;let mut fingerprint=0u64;
 let mut high=frame.view().run.floor;let mut total=0.;let mut inside=false;
 let mut start=(0usize,0u8,String::new(),String::new(),0u8,0i32);
 let mut cost=[0i32;9];let mut triggers=0;let mut choices=0;
 let boundary=early_reward::Boundary::parse("fw-early/nonfinal-v1");
 let status=loop{
    if let Some(end)=d.environment().outcome(){break format!("{end:?}")}
    if d.navigation_loop(){break "PolicyNavigationLoop".into()}
    if j.prefix.len()+steps.len()>=2500{break "Truncated".into()}
    let v=frame.view();let combat=v.combat.is_some();let t=steps.len();
    if j.fight && t==0{assert!(combat);}
    if combat && !inside{
        let (name,tier,stage)=d.environment().encounter().unwrap_or(("unknown","Special",0));
        start=(t,v.run.act,name.into(),tier.into(),stage,hp(v));
        if stage>0{seen.push(stage)}
    }
    let phys=physical(&frame);assert!(!phys.is_empty());
    for id in &phys{if matches!(v.menu[*id],CombatResolveChoice{..}|CombatResolveChoiceTakeFirst{..}|PlayCard{..}|DrinkPotion{..}|EndTurn){assert!(combat);}}
    if combat && phys.iter().any(|&i|matches!(v.menu[i],CombatResolveChoice{..}|CombatResolveChoiceTakeFirst{..})){choices+=1;}
    let use_f=j.arm.as_bytes()[usize::from(combat)]==b'F';
    let sample=enc.encode(v,a);let p=prepare(sample,a,features);
    assert!(p.actions.iter().map(|x|x[2] as usize).eq(phys.iter().copied()));
    let prediction=session.profile(&p,&Graph::default()).0;
    let bv=prediction.values[0];
    let (logits,probs,fvalue,raw_weights,scale)=if use_f{
        let obs=d.environment().observe();let Menu::Run(bind)=&obs.bindings else{panic!()};
        assert_eq!(bind,v.menu);assert_eq!(obs.combat.is_some(),combat);
        let (s,actions)=features::encode(&obs,Some(v.targets));
        let raw=Lightweight.batch(&[&obs]).pop().unwrap().logits;
        let m=raw.iter().copied().fold(f32::NEG_INFINITY,f32::max);
        let a=phys.iter().map(|&i|actions[i].clone()).collect::<Vec<_>>();
        let pr=phys.iter().map(|&i|(raw[i]-m).clamp(-18.,0.)).collect::<Vec<_>>();
        let (l,val)=f.scores(&s,&a,&pr);let peak=l[best(&l)];
        let w=l.iter().map(|x|(x-peak).exp()).collect::<Vec<_>>();let sum=w.iter().sum::<f32>();
        (l,w.iter().map(|x|x/sum).collect(),Some(val),w,sum)
    }else{(prediction.logits,prediction.prob.clone(),None,prediction.prob,1.)};
    assert!(logits.iter().all(|x|x.is_finite()) && bv.is_finite());
    let greedy=best(&logits);
    let mut local=if j.sample && !(t==0 && j.forced.is_some()){
        let mut u=rng.gen::<f32>()*scale;raw_weights.iter().position(|&w|{u-=w;u<0.}).unwrap_or(greedy)
    }else{greedy};
    let intended=phys[local];let mut changed=false;
    if j.arm=="CC" {if let Some(action)=correct(v,v.menu[intended]){
        local=phys.iter().position(|&i|v.menu[i]==action).unwrap();triggers+=1;changed=true;
    }}
    if t==0 {if let Some(id)=j.forced{local=phys.iter().position(|&x|x==id).expect("candidate on menu");}}
    let id=phys[local];let action=v.menu[id];
    if !j.compact || (t==0 && j.audit){
        let tags=category(v);
        if !tags.is_empty() || (t==0 && j.audit){
          let menu:Vec<_>=phys.iter().map(|&i|format!("{:?}",v.menu[i])).collect();
          let mut row=json!({"t":t,"tags":tags,"menu":menu,"phys":phys,"hp":hp(v),"max":maxhp(v),"gold":v.run.gold,"rest":v.run.rest_options,
            "rewards":v.run.rewards,"potions":v.combat.map_or(&v.run.potions,|b|&b.potions),"blood":phys.iter().map(|&i|blood(v,v.menu[i])).collect::<Vec<_>>(),"card":v.run.card_reward,"chosen":id,"intended":intended,"corrected":changed,"act":v.run.act,"floor":v.run.floor});
          if j.audit && (j.prefix.is_empty() || t==0){
            let inputs=Input::build(&p,&b.forms,true);
            let nodes:Vec<_>=sample.entities.iter().enumerate().filter(|(_,e)|[Kind::Run,Kind::Player,Kind::Potion,Kind::Shop,Kind::Reward,Kind::Rest].iter().any(|k|e.kind==*k as i32) || e.zone==28 || e.zone==29 || e.zone==30).map(|(i,e)|{
               let s=e.value_offset as usize;json!([i,e.kind,e.zone,atom_text(e.identity,a,&sample.text),&sample.values[s..s+e.value_count as usize],inputs.num[i].as_slice()])
            }).collect();
            row["encoded"]=json!(nodes);row["roles"]=json!(p.actions);row["logits"]=json!(logits);
            row["run"]=json!(v.run);row["board"]=json!(v.combat);
          }
          if !j.compact{diag.push(row.clone());}
          if t==0 && j.audit{root=row;}
        }
    }
    let next=match d.step(&frame,local){Ok(next)=>next,Err(e)=>break format!("{e:?}")};let nv=next.view();
    let delta=hp(nv)-hp(v);let dg=nv.run.gold-v.run.gold;
    let dn=nv.run.deck.len() as i32-v.run.deck.len() as i32;
    let dp=belt(nv) as i32-belt(v) as i32;
    let levels=|v:View|v.run.deck.iter().map(|c|i32::from(c.level)).sum::<i32>();
    let du=levels(nv)-levels(v);
    if !j.compact && (dg!=0||dn!=0||dp!=0||du!=0||v.run.deck!=nv.run.deck){changes.push(json!([t,dg,dn,du,dp,format!("{action:?}")]))}
    for (x,y) in cost.iter_mut().zip([dg.max(0),(-dg).max(0),dn.max(0),(-dn).max(0),du.max(0),dp.max(0),(-dp).max(0),if combat{(-delta).max(0)}else{0},i32::from(matches!(action,DrinkPotion{..}|UsePotionOutOfCombat{..}))]){*x+=y;}
    let dead=matches!(d.environment().outcome(),Some(Outcome::Death));
    let end=combat && (nv.combat.is_none()||d.environment().outcome().is_some());
    let won=if end && !dead{start.4}else{0};
    if won>0{passed.push(won)}
    if end{fights.push(json!([start.0,start.1,start.2,start.3,start.4,start.5,hp(nv),!dead,t+1-start.0]));}
    let reward=boundary.transition((nv.run.floor-high).max(0) as u32,won,matches!(d.environment().outcome(),Some(Outcome::Victory)));
    high=high.max(nv.run.floor);total+=reward;
    steps.push(json!([id,local,probs,bv,fvalue,reward,combat]));
    fingerprint=fingerprint.rotate_left(7)^id as u64;
    inside=combat;frame=next;
    if end && j.fight{break if dead{"Death"}else{"BattleVictory"}.into();}
 };
 json!({"seed":j.seed,"rng":j.rng,"arm":j.arm,"sample":j.sample,"status":status,"floor":high,"act":frame.view().run.act,"hp":hp(frame.view()),"gold":frame.view().run.gold,
 "reward":total,"seen":seen,"passed":passed,"cost":cost,"trace":steps,"fights":fights,"diag":diag,"changes":changes,"triggers":triggers,"choices":choices,"root":root,"hash":format!("{fingerprint:016x}")})
}
fn main(){
 let args:Vec<_>=std::env::args().collect();let a=Assets::load();let f=Features::frozen(&a);
 let b=Bnet::load(Path::new(&args[1]),&f,&Rules::load());assert_eq!(b.mode,"B2");
 let fw=fw::Frozen::load(fs::read(&args[2]).unwrap().chunks_exact(4).map(|s|f32::from_le_bytes(s.try_into().unwrap())).collect());
 for l in io::stdin().lock().lines(){let j:Job=serde_json::from_str(&l.unwrap()).unwrap();println!("{}",episode(&j,&a,&f,&b,&fw));}
}
