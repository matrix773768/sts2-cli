//! Research only. Root, reference, other open, queued, B/C forced and B/C rollouts.
//! A single top-level meter survives recursive calls to collect_batch.
use super::*;
use std::cell::Cell;
#[derive(Default,Copy,Clone)]
pub(super) struct Config {
    pub on:bool, pub mode:u64,pub trace:bool, pub cap:usize, pub variant:usize, pub dose:usize, pub observe:bool, pub twin:bool,pub guard:bool,pub watch:bool,pub challenge:usize,pub tier:usize,pub anchor:usize
}
impl Config {
    pub fn zero(self)->bool{self.mode==2}
    pub fn skip(self,k:usize)->bool{
        match self.mode{
            2=>true,
            3|7=>k!=1,                 // only the root
            4|5=>k==2||k==5,        // skip forced and queued, keep B/C rollout
            6=>k!=6,                // B/C rollout alone
            _=>false
        }
    }
    /// Public multiplicity, hand and energy only. Independent of actual RNG and outcome.
    pub fn amount(self,v:View,cap:usize)->(usize,usize,i32) {
        let limit=self.limit(cap);let b=v.combat.unwrap();
        let targets=b.enemies.iter().filter(|e|e.hp>0).count();
        let legal=v.menu.len()-usize::from(v.masked.is_some());
        let n=if self.tier==0{limit}
          else if targets>=2 && legal>=6 && b.energy>=1{limit}
          else if legal>=10&&b.energy>=3{144.min(limit)}
          else if self.tier==2 && legal<=5 && b.energy<=1{64}
          else{96.min(limit)};
        assert!(n<=limit);
        (n,targets,b.energy)
    }
    pub fn limit(self,cap:usize)->usize{if self.mode!=0&&self.cap!=0{self.cap}else{cap}}
}
#[derive(Default)]
struct Meter {
    paid:[[u64;5];13], path:[[u64;5];13], times:[u64;8], chance:usize, active:bool,
    twins:Vec<Value>,roots:Vec<Value>, public:Vec<Value>, start:[u64;2]
}
thread_local!{
  static CFG:Cell<Config>=Cell::new(Config::default());
  static COST:RefCell<Meter>=RefCell::new(Meter::default());
}
pub(super) fn cfg()->Config{CFG.with(|s|s.get())}
pub(super) fn begin(p:&Value){
    let c=Config{on:p.is_object(),mode:p["mode"].as_u64().unwrap_or(0),cap:p["cap"].as_u64().unwrap_or(0)as usize,
        tier:p["tier"].as_u64().unwrap_or(0)as usize,challenge:p["challenge"].as_u64().unwrap_or(0)as usize,guard:p["guard"]==true,watch:p["watch"]==true,trace:p["trace"]==true,anchor:p["anchor"].as_u64().unwrap_or(0)as usize,observe:p["observe"]==true,twin:p["twin"]==true,dose:p["dose"].as_u64().unwrap_or(0)as usize,variant:p["variant"].as_u64().unwrap_or(0)as usize};
    assert!(c.mode<=7&&c.cap<=384&&c.dose<=8 && c.challenge<=8);
    co_net::por_gate(c.zero());
    CFG.with(|k|k.set(c));COST.with_borrow_mut(|a|*a=Meter::default());
}
pub(super) fn ns(t:Instant)->u64{t.elapsed().as_nanos()as u64}
pub(super) fn paid(k:usize,actor:bool,enc:u64,f:u64,solve:u64){
    COST.with_borrow_mut(|a|{
        let j=if k==5||k==6{k+a.chance*3}else{k};
        for (i,x) in [1,actor as u64,enc,f,solve].into_iter().enumerate(){
            a.paid[j][i]+=x;if a.active{a.path[j][i]+=x;}
        }
    })
}
pub(super) fn chance(which:usize){COST.with_borrow_mut(|a|a.chance=which);}
pub(super) fn start(step:u64,entry:u64,v:View){
    anchor::clear();
    COST.with_borrow_mut(|a|{
        a.path=Default::default();a.times=[0;8];a.chance=0;a.active=true;
        a.start=[step,entry];
        if cfg().trace{
            a.public.push(json!({"step":step,"board":v.combat,"masked":v.masked,
             "legal":v.menu.iter().map(|x|format!("{x:?}")).collect::<Vec<_>>() }));
        }
    });
}
pub(super) fn cost(i:usize,t:Instant){
    let dt=ns(t);COST.with_borrow_mut(|a|a.times[i]+=dt);
}
pub(super) fn end(log:&Value,plan:bool,native:usize,base:usize){
    COST.with_borrow_mut(|a|{
        assert!(a.active&&log["step"]==a.start[0]);
        a.active=false;
        let mut t=[0u64;5];for i in 0..5{t[i]=a.path[3][i]+a.path[4][i];}
        a.roots.push(json!([a.start,a.times,t,plan,native!=base,a.path[3][0],
            a.path[5][0],a.path[6][0],a.path[8][0],a.path[9][0]]));
    })
}
pub(super) fn finish()->Value{
    let c=cfg();
    let inner=co_net::por_gate(false);
    COST.with_borrow_mut(|a|{
        assert!(!a.active);
        assert_eq!(inner[0],a.paid[1..].iter().map(|p|p[1]).sum::<u64>());
        assert_eq!(inner[1],a.paid[0][1]);
        assert!(!c.zero()||inner[0]==0);
        json!({"counts":inner,"paid":a.paid,"mode":c.mode,"cap":c.cap,"variant":c.variant,
             "twins":a.twins,"poraudit":if c.observe{observation::take()}else{Value::Null},"roots":a.roots,"public":a.public})
    })
}
#[path="resources.rs"] mod resources;
#[path="combo.rs"] pub(super) mod combo;
pub(super) fn pin(v:View,i:usize,reference:bool){combo::first(v,i,reference);}
pub(super) fn forget(){combo::forget();}
pub(super) fn rank(v:View,stage:usize,path:&[usize])->Vec<usize>{
    if cfg().variant==0{resources::rank(v,stage,path)}else{combo::solve(v,stage,path)}
}
fn request(q:Value)->Value{
    println!("{}",q);
    std::io::stdout().flush().unwrap();
    let mut line=String::new();
    std::io::stdin().read_line(&mut line).unwrap();
    serde_json::from_str(line.trim()).expect("research IPC")
}
// Optional second look only on unplanned roots without a previous C commitment.
// Return one executable action. No information about future actual randomness is read.
#[allow(clippy::too_many_arguments)]
pub(super) fn compare(a:&Assets, f:&Features,r:&Rules,net:&Policy,job:&Value,
    d:&Driver,v:View,baseline:usize,ranked:&[usize],step:usize,entry:usize,room:&str,log:&Value)->usize{
    let c=cfg();let menu=all_ranked(v,ranked);
    assert!(menu.contains(&baseline)&&c.dose>0);
    let table:Vec<_>=menu.iter().map(|&i|json!([i,audit_binding(v,i)])).collect();
    let reply=request(json!({"por_keys":{"step":step,"entry":entry,"act":v.run.act,"room":room,
       "baseline":baseline,"ranked":table,"b":v.combat,"dose":c.dose,"prefixes":log["prefixes"]}}));
    if reply.is_null(){return baseline;}
    let keys:Vec<u64>=serde_json::from_value(reply["keys"].clone()).unwrap();
    let actions:Vec<usize>=serde_json::from_value(reply["actions"].clone()).unwrap();
    assert!(keys.len()==c.dose&&keys.iter().enumerate().all(|(i,k)|!keys[..i].contains(k)));
    assert!(actions.len()>=2&&actions.len()<=8&&actions[0]==baseline&&actions.iter().enumerate().all(|(j,k)|menu.contains(k)&&!actions[..j].contains(k)));
    chance(2);
    let tests:Vec<_>=actions.iter().map(|&i|cache_samples(a,f,r,net,job,d,v,i,&keys)).collect();
    let picked=request(json!({"por_eval":tests,"deck":v.run.deck})).as_u64().unwrap()as usize;
    assert!(actions.contains(&picked)&&Some(picked)!=v.masked);picked
}
#[path="observation.rs"] pub(super) mod observation;
/// Offline open-loop generation on the actual public root. No look at existing logits or menu.
pub(super) fn shadow(d:&Driver,v:View,a:&Assets,f:&Features,r:&Rules,net:&Policy,salt:u64){
    let c=cfg();
    assert!(c.twin && c.mode==0 && !c.observe);
    let saved=COST.with_borrow_mut(|q|std::mem::take(q));
    let mut pairs=Vec::new();
    let old=[(0,96),(2,96),(2,256),(2,384)];
    let fresh=[(5,96),(6,96),(5,192),(6,192),(6,448)];
    let cases:&[(usize,usize)]=if c.guard{&fresh}else{&old};
    for &(variant,cap) in cases {
        CFG.with(|s|s.set(Config{mode:2,cap,variant,guard:c.guard,..Config::default()}));
        let t=Instant::now();let prior=rank(v,1,&[]);let order_ns=ns(t);
        let t=Instant::now();
        let mut out=open_plan(d,a,f,r,net,&prior,salt,cap);
        let elapsed=ns(t);
        let m=COST.with_borrow_mut(|q|std::mem::take(q));
        assert!(m.paid.iter().all(|z|z[1]==0));
        for x in &mut out.choices {out.card_table.expand(&mut x["end"]);}
        pairs.push(json!({"variant":variant,"cap":cap,"stats":out.stats(),"generation_ns":elapsed,
             "root_ns":order_ns,"order":prior,"times":m.times,"calls":m.paid,"choices":out.choices}));
    }
    CFG.with(|s|s.set(c));
    COST.with_borrow_mut(|q|{*q=saved;q.twins.push(json!([v.run.deck,pairs]));});
}
#[path="anchor.rs"] pub(super) mod anchor;
#[path="challenge.rs"] pub(super) mod challenge;
