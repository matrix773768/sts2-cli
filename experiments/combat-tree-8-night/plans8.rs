//! Bounded common root menu. Only deterministic edges enter the prefix arena.
//! Every stochastic/choice frontier stores a pre-action state and an executable last action.
//! Endpoint diversity is proposal pruning only, never a claim of state equivalence.
use super::*;
use tactics8::*;
use std::panic::{catch_unwind,AssertUnwindSafe,resume_unwind};
pub const END:usize=0;
pub const RANDOM:usize=1;
pub const WIN:usize=2;
pub const DEAD:usize=3;
pub const CHOICE:usize=4;
pub const SHORT:usize=5;
pub struct Head{pub d:Driver,pub f:Frame,pub path:Vec<usize>,pub sunk:f64}
pub struct Tip{pub id:usize,pub last:usize,pub kind:usize,pub estimate:f64,pub summary:[i32;7]}
impl Tip{
    pub fn path(&self,m:&Menu)->Vec<usize>{
        let mut seq=m.heads[self.id].path.clone();seq.push(self.last);seq
    }
}
pub struct Menu{
    pub heads:Vec<Head>,pub plans:Vec<Tip>,pub tried:usize,pub expanded:usize,pub front:usize,pub guards:usize,
    pub cut:usize,pub forks:usize,pub time:u64,pub index:u64
}
enum Attempt{Unseen,Settled(i32),Observed(Frame)}
fn guarded(d:&mut Driver,f:&Frame,i:usize)->Res<Attempt>{
    use sts2_core::{REP12_SPECULATIVE as spec,REP12_OPEN as open,REP12_KNOWN as known};
    // The materialized pile has a bulk draw path. OPEN is ONLY correct for deferred draws.
    // Here Closed + speculative stops all draw requests at their API, before the first observation.
    assert!(!spec.with(|q|q.replace(true)));assert!(!open.with(|q|q.get()));
    let v=catch_unwind(AssertUnwindSafe(||step(d,f,i)));
    spec.with(|q|q.set(false));open.with(|q|q.set(false));known.with(|q|q.set(0));
    match v{
        Ok(g)=>{
            let after=g?;
            if let (Some(x),Some(y))=(f.view().combat,after.view().combat){
                if x.bag!=y.bag||x.top!=y.top||x.bottom!=y.bottom{return Ok(Attempt::Unseen)}
            }
            Ok(Attempt::Observed(after))
        }
        Err(e)=>{
            if let Some(y)=e.downcast_ref::<sts2_core::OpenSettled>(){return Ok(Attempt::Settled(y.0))}
            if matches!(e.downcast_ref::<&str>(),Some(&"rep12-draw")|Some(&"rep12-chance")){return Ok(Attempt::Unseen)}
            resume_unwind(e)
        }
    }
}
fn summary(b:&Board,t:usize)->[i32;7]{
    [hp(b),incoming(b),b.hp,power(&b.powers,"Strength"),b.potions.len()as i32,alive(b)as i32,t as i32]
}
fn metric(b:&Board,sand:bool)->f64{
    -b.hp as f64+tail(b)+immediate(b)*0.76+if sand{sand8::ordering(b)}else{0.}
}
fn cmp(a:f64,b:f64)->std::cmp::Ordering{a.total_cmp(&b)}
fn collect(m:&mut Menu,id:usize,depth:usize,limit:usize,effort:usize,children:&mut Vec<(f64,usize,[i32;7])>,sand:bool)->Res<()>{
    let mut ids=order(&m.heads[id].f,0,if depth==0{26}else{9});
    if sand{
        if let Some(i)=sand8::offer(&m.heads[id].f){ids.retain(|&n|n!=i);ids.insert(0,i)}
    }
    let v=m.heads[id].f.view();
    if let Some(i)=v.menu.iter().position(|a|matches!(a,Action::EndTurn)){
        if !ids.contains(&i){ids.push(i)}
    }
    m.expanded+=1;
    for j in ids{
        let parent=&m.heads[id];let v=parent.f.view();let b=v.combat.unwrap();let a=v.menu[j];
        let sunk=parent.sunk+cost(b,a);
        let rate=rank(b,a,0);
        let estimate=metric(b,sand)+sunk;
        let mut tip=Tip{id,last:j,kind:END,estimate,summary:summary(b,END)};
        if matches!(a,Action::EndTurn){
            m.plans.push(tip);continue
        }
        if m.tried>=effort{m.cut+=1;continue}
        if depth>0&&matches!(a,Action::DiscardPotion{..}){continue}
        let mut copy=parent.d.clone();m.tried+=1;
        let attempt=guarded(&mut copy,&parent.f,j)?;
        match attempt{
            Attempt::Unseen=>{
                m.guards+=1;tip.kind=RANDOM;
                tip.estimate-=((rate.clamp(0,650)as f64)*0.017+1.7*b.energy as f64).min(15.);
                tip.summary=summary(b,RANDOM);tip.summary[3]=rate;
            }
            Attempt::Settled(h)=>{
                tip.kind=if h>0{WIN}else{DEAD};
                tip.estimate=sunk-h as f64+if h<=0{180.}else{0.};
                tip.summary=[0,0,h,0,b.potions.len()as i32,0,tip.kind as i32];
            }
            Attempt::Observed(af)=>{
                if let Some(after)=af.view().combat{
                    let predicted=metric(after,sand)+sunk;
                    let state=summary(after,if after.choice.is_some(){CHOICE}else{SHORT});
                    if after.choice.is_some()||after.turn!=b.turn||depth+1>=limit{
                        tip.kind=state[6]as usize;
                        tip.estimate=predicted-1.75*after.energy as f64;tip.summary=state;
                    }else{
                        let mut path=parent.path.clone();path.push(j);
                        let ix=m.heads.len();
                        children.push((predicted-2.8*after.energy as f64-0.002*rate as f64,ix,state));
                        m.heads.push(Head{d:copy,f:af,path,sunk});
                        continue
                    }
                }else{
                    let h=if copy.environment().outcome()==Some(Outcome::Death){0}else{af.view().run.hp};
                    tip.kind=if h>0{WIN}else{DEAD};
                    tip.estimate=sunk-h as f64+if h<=0{180.}else{0.};
                    tip.summary=[0,0,h,0,b.potions.len()as i32,0,tip.kind as i32]
                }
            }
        }
        m.plans.push(tip);
    }
    Ok(())
}
// Distinguish damage assignment and pending effects for proposal diversity.
// This is just a beam key; subsequent prices never re-use an estimate on this basis.
fn group_key(f:&Frame,action:Option<usize>,focused:bool)->u64{
    if !focused{return 0}
    use std::hash::{Hash,Hasher,DefaultHasher};
    let v=f.view();let b=v.combat.unwrap();
    let mut w=DefaultHasher::new();
    (b.energy,&b.powers,&b.potions).hash(&mut w);
    for e in &b.enemies{(&e.kind,e.hp,e.block,&e.powers).hash(&mut w)}
    if let Some(i)=action{
        match v.menu[i]{
            Action::PlayCard{hand_idx,target}=>(&b.hand[hand_idx],target).hash(&mut w),
            Action::DrinkPotion{potion_slot,target}=>(potion_slot,target).hash(&mut w),
            _=>i.hash(&mut w)
        }
    }
    w.finish()
}
pub fn build(d:&Driver,f:&Frame,width:usize,beam:usize,effort:usize,limit:usize)->Res<Menu>{
    propose(d,f,width,beam,effort,limit,false,false)
}
pub fn propose(d:&Driver,f:&Frame,width:usize,beam:usize,effort:usize,limit:usize,focused:bool,sand:bool)->Res<Menu>{
    let clock=|f:&Frame|if sand{sand8::left(f.view().combat.unwrap())}else{0};
    let t=Instant::now();
    let mut m=Menu{heads:vec![Head{d:d.clone(),f:f.clone(),path:vec![],sunk:0.}],plans:vec![],
        tried:0,expanded:0,front:0,guards:0,cut:0,forks:0,time:0,index:0};
    let mut group=vec![0];
    for depth in 0..limit{
        let mut next=Vec::new();
        for id in group{collect(&mut m,id,depth,limit,effort,&mut next,sand)?}
        if next.is_empty(){break}
        let now=Instant::now();
        next.sort_by(|x,y|cmp(x.0,y.0));
        let mut used=Vec::new();group=vec![];
        for (_,j,k)in &next{
            let key=(*k,group_key(&m.heads[*j].f,None,focused),clock(&m.heads[*j].f));
            if !used.contains(&key){used.push(key);group.push(*j);if group.len()>=beam{break}}
        }
        for (_,j,_)in &next{
            if group.len()>=beam{break}
            if !group.contains(j){group.push(*j)}
        }
        m.cut+=next.len()-group.len();
        m.index+=now.elapsed().as_nanos()as u64;
    }
    let index=Instant::now();
    m.plans.sort_by(|x,y|cmp(x.estimate,y.estimate));
    m.front=m.plans.len();
    // Keep different kinds of progress, fill remaining slots with the best unresolved ties.
    let mut seen=Vec::new();let mut rest=Vec::new();let mut keep=Vec::new();
    for p in std::mem::take(&mut m.plans){
        let bind=(p.kind==RANDOM||p.kind==CHOICE||p.kind==SHORT).then_some(p.last);
        let key=(p.summary,group_key(&m.heads[p.id].f,bind,focused),clock(&m.heads[p.id].f));
        if keep.len()<width&&!seen.contains(&key){seen.push(key);keep.push(p)}
        else{rest.push(p)}
    }
    if keep.len()<2{keep.extend(rest.into_iter().take(2-keep.len()))}
    m.plans=keep;
    if m.plans.len()<2{
        let b=f.view().combat.unwrap();
        for j in order(f,0,2){
            if m.plans.iter().any(|p|p.id==0&&p.last==j){continue}
            m.plans.push(Tip{id:0,last:j,kind:SHORT,estimate:metric(b,sand),summary:summary(b,SHORT)});
            if m.plans.len()>=2{break}
        }
    }
    if m.plans.is_empty(){return Err("empty-frontier".into())}
    m.forks=m.plans.iter().map(|v|m.heads[v.id].path.len()).sum::<usize>();
    m.index+=index.elapsed().as_nanos()as u64;
    m.time=t.elapsed().as_nanos()as u64;
    Ok(m)
}
