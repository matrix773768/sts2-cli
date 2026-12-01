use serde::Deserialize;
use serde_json::{json,Value};
use spire_engine::{entity_input::{Driver,Frame,View},public::{RunFacts,CardFact}};
use std::{collections::BTreeMap,io::{self,BufRead}};
#[derive(Deserialize)]
struct Job{seed:u32,tape:Vec<usize>,#[serde(default)]prefix:Vec<usize>,#[serde(default)]detail:bool}
fn step(d:&mut Driver,f:&Frame,id:usize)->Frame{
 let i=(0..f.view().menu.len()).position(|i|f.native_index(i)==Some(id)).unwrap();
 d.step(f,i).expect("verified physical replay")
}
fn hp(v:View)->i32{v.combat.map_or(v.run.hp,|b|b.hp)}
fn gold(v:View)->i32{v.combat.map_or(v.run.gold,|b|b.gold)}
fn belt(v:View)->&[String]{v.combat.map_or(v.run.potions.as_slice(),|b|b.potions.as_slice())}
fn level_bag(deck:&[CardFact])->BTreeMap<(&str,u16),i32>{
 let mut m=BTreeMap::new();
 for c in deck{*m.entry((c.kind.as_str(),c.level)).or_default()+=1;}
 m
}
fn deck_diff(a:&RunFacts,b:&RunFacts)->Vec<Value>{
 let mut diff=level_bag(&b.deck);
 for (key,n) in level_bag(&a.deck){*diff.entry(key).or_default()-=n;}
 let mut kinds=BTreeMap::<_,(Vec<u16>,Vec<u16>)>::new();
 for ((name,l),n) in diff{
    let (old,new)=kinds.entry(name).or_default();
    for _ in 0..n.abs(){if n<0{old.push(l)}else{new.push(l)}}
 }
 let mut out=vec![];
 for (name,(old,new)) in kinds{
   for i in 0..old.len().max(new.len()){
     out.push(json!([name,old.get(i),new.get(i)]));
   }
 }
 out
}
fn public(v:View)->Value{json!({"run":v.run,"board":v.combat,"masked":v.masked,"menu":v.menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>(),"targets":v.targets})}
fn run(j:Job)->Value{
 let mut d=Driver::new(j.seed);let mut f=d.observe();
 for id in j.prefix{f=step(&mut d,&f,id);}
 let initial=if j.detail{public(f.view())}else{Value::Null};
 let mut events=vec![];let mut counts=[0i32;10];
 for (t,id) in j.tape.iter().enumerate(){
    let before=f.view();let nf=step(&mut d,&f,*id);let after=nf.view();
    let dg=gold(after)-gold(before);let dh=hp(after)-hp(before);
    let deck=if before.run.deck!=after.run.deck{deck_diff(before.run,after.run)}else{vec![]};
    let (p0,p1)=(belt(before),belt(after));
    let mut change=BTreeMap::<&str,i32>::new();
    if p0!=p1{for s in p0{*change.entry(s).or_default()-=1;}for s in p1{*change.entry(s).or_default()+=1;}}
    change.retain(|_,v|*v!=0);
    counts[0]+=dg.max(0);counts[1]+=(-dg).max(0);
    for c in &deck{
       match (c[1].as_i64(),c[2].as_i64()){
          (Some(x),Some(y))=>counts[4]+=(y-x).max(0) as i32,
          (None,Some(_))=>counts[2]+=1,(Some(_),None)=>counts[3]+=1,_=>unreachable!(),
       }
    }
    counts[5]+=change.values().map(|x|(*x).max(0)).sum::<i32>();
    counts[6]+=change.values().map(|x|(-*x).max(0)).sum::<i32>();
    if before.combat.is_some(){counts[7]+=(-dh).max(0);counts[8]+=dh.max(0);}
    if matches!(before.menu[*id],sts2_core::run_manager::RunAction::DrinkPotion{..}|sts2_core::run_manager::RunAction::UsePotionOutOfCombat{..}){counts[9]+=1;}
    if j.detail||dg!=0||dh!=0||!deck.is_empty()||!change.is_empty(){events.push(json!([t,format!("{:?}",before.menu[*id]),dg,dh,deck,change]));}
    f=nf;
 }
 json!({"seed":j.seed,"counts":counts,"events":events,"initial":initial,"after":if j.detail{public(f.view())}else{Value::Null},"hp":hp(f.view()),"gold":gold(f.view()),"floor":f.view().run.floor})
}
fn main(){for line in io::stdin().lock().lines(){let j=serde_json::from_str(&line.unwrap()).unwrap();println!("{}",run(j));}}
