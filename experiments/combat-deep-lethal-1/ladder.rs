//! Offline finite-support oracle. Exogenous known piles, no access to the live draw order.
//! All unresolved events retain mass. Equal public histories branch together.
use super::*;
use sts2_core::run_manager::{ActionResult,RunManager,Phase};
use std::panic::{catch_unwind,AssertUnwindSafe};
use std::collections::BTreeMap;
type Worlds=Vec<(u32,RunManager)>;
fn actions(r:&RunManager)->Vec<RunAction>{r.get_available_actions()}
fn mark(r:&RunManager)->i32{r.run_state.current_hp as i32}
fn obs(r:&RunManager)->String{
    serde_json::to_string(&(spire_engine::public::board(r.combat.as_ref().unwrap()),format!("{:?}",actions(r)))).unwrap()
}
// Guard copy traverses the existing unknown-event traps. Physical copy stays in the
// normal undeferred draw representation. The solver sees only ordinary public views.
fn transit(r:&RunManager,a:RunAction)->Result<RunManager,i32>{
    let mut probe=r.clone();
    let p=&mut probe.combat.as_mut().unwrap().player;
    p.deferred_draw_order=true;
    p.pinned_top=p.draw.iter().filter(|u|!p.pinned_bottom.contains(u)).copied().collect();
    sts2_core::REP12_OPEN.with(|v|v.set(true));
    sts2_core::REP12_SPECULATIVE.with(|v|v.set(true));
    let edge=catch_unwind(AssertUnwindSafe(||probe.take_action(a)));
    sts2_core::REP12_OPEN.with(|v|v.set(false));
    sts2_core::REP12_SPECULATIVE.with(|v|v.set(false));
    sts2_core::REP12_KNOWN.with(|v|v.set(0));
    let mut won=None;
    match edge{
        Ok(ActionResult::Advanced|ActionResult::RunOver)=>{},
        Ok(_)=>return Err(-3),
        Err(z)=>{
            if let Some(t)=z.downcast_ref::<sts2_core::OpenSettled>(){won=Some(t.0);}
            else{match z.downcast_ref::<&str>(){
                Some(&"rep12-chance")=>return Err(-1),
                Some(&"rep12-draw")=>return Err(-2),
                _=>std::panic::resume_unwind(z),
            }}
        }
    }
    let mut step=r.clone();
    match step.take_action(a){ActionResult::Advanced|ActionResult::RunOver=>{},_=>return Err(-3)}
    if let Some(hp)=won{
        if mark(&step)!=hp||hp<=0{return Err(-4)}
        return Err(hp)
    }
    if step.phase()!=Phase::Combat||step.combat.is_none()||step.is_over(){
        if mark(&step)<=0{return Err(0)}
        return Err(-4)
    }
    let Some(s)=probe.combat.as_mut()else{return Err(-4)};
    let live=step.combat.as_ref().unwrap();
    s.player.deferred_draw_order=false;
    s.player.pinned_top=live.player.pinned_top.clone();
    s.player.pinned_bottom=live.player.pinned_bottom.clone();
    if s!=live {
        // Distinguish the open-guard singleton RNG shortcut from other mismatches.
        // Do not certify mismatches. Normal execution always retains the real cursors.
        s.run_rng=live.run_rng.clone();s.rng=live.rng.clone();
        return Err(if s==live{-7}else{-4})
    }
    Ok(step)
}
struct Study{
    round:u16,limit:usize,edge:usize,reverse:bool,pot:bool,codes:[usize;8],example:Vec<Vec<usize>>,data:Vec<i64>,menus:Vec<Vec<String>>,index:BTreeMap<Vec<String>,i64>,
}
impl Study{
    // leaf: mask, 0, outcome. node: mask, action_count+1, menu, current round,
    // physical HP, enemy residual, then action index, child count, packed descendants.
    fn leaf(&mut self,m:u32,code:i32,path:&[usize]){
        if code<0{
            let slot=(-code)as usize;self.codes[slot]+=m.count_ones()as usize;
            if self.example[slot].is_empty(){self.example[slot]=path.to_vec();}
        }
        self.data.extend([m as i64,0,code as i64]);
    }
    fn expand(&mut self,ws:Worlds,path:&mut Vec<usize>){
        let m=ws.iter().fold(0,|acc,(i,_)|acc|*i);
        if self.edge>=self.limit||path.len()>=40{return self.leaf(m,-5,path)}
        let r=&ws[0].1;let s=r.combat.as_ref().unwrap();
        let board=spire_engine::public::board(s);
        if s.round>self.round+1{return self.leaf(m,0,path)}
        let menu=actions(r);
        if menu.is_empty(){return self.leaf(m,-6,path)}
        let labels=menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>();
        let key=match self.index.get(&labels){
            Some(x)=>*x,None=>{let x=self.menus.len()as i64;self.menus.push(labels.clone());self.index.insert(labels,x);x}
        };
        let at=self.data.len();
        self.data.extend([m as i64,1,key,s.round as i64,board.hp as i64,board.enemies.iter().map(|e|e.hp.max(0)as i64).sum()]);
        for slot in 0..menu.len(){
            let i=if self.reverse{menu.len()-1-slot}else{slot};let a=menu[i];
            if !self.pot && matches!(a,DrinkPotion{..}|DiscardPotion{..}){continue}
            if s.round>self.round && matches!(a,EndTurn){continue}
            self.data[at+1]+=1;path.push(i);
            let mut next=BTreeMap::<String,Worlds>::new();let mut end=BTreeMap::<i32,u32>::new();
            for (id,prior) in &ws{
                let state=if self.edge>=self.limit{Err(-5)}else{self.edge+=1;transit(prior,a)};
                match state{
                    Err(n)=>{*end.entry(n).or_insert(0)|=*id;}
                    Ok(v)=>{
                        let k=if ws.len()==1{String::new()}else{obs(&v)};
                        next.entry(k).or_default().push((*id,v));
                    }
                }
            }
            self.data.extend([i as i64,(next.len()+end.len())as i64]);
            for (v,mask) in end{self.leaf(mask,v,path);}
            for (_,states) in next{self.expand(states,path);}
            path.pop();
        }
    }
}
pub(super) fn tree(d:&Driver,q:&Value)->Value{
    let base=d.environment().cd_native();
    let k=q["k"].as_u64().unwrap()as usize;let offset=q["top"].as_u64().unwrap()as usize;
    let mut ws=vec![];
    assert!(k<=4 && q["world"]==0);
    let cases=(1..=k).product::<usize>();let root=obs(base);
    for code in 0..cases{
        let mut v=base.clone();let p=&mut v.combat.as_mut().unwrap().player;
        let mut a=p.draw[offset..offset+k].to_vec();let mut n=code;
        for j in 0..k{let h=n%(k-j);n/=k-j;p.draw[offset+j]=a.remove(h);}
        assert_eq!(obs(&v),root);ws.push((1u32<<code,v))
    }
    let mut t=Study{round:base.combat.as_ref().unwrap().round,limit:q["limit"].as_u64().unwrap()as usize,
        edge:0,reverse:q["backwards"]==true,pot:q["pot"]==true,codes:[0;8],example:vec![vec![];8],data:vec![],menus:vec![],index:BTreeMap::new()};
    t.expand(ws,&mut Vec::new());
    json!({"cases":cases,"steps":t.edge,"fail":t.codes,"examples":t.example,"menus":t.menus,"data":t.data})
}
// Independent physical replay uses Driver, including normal post-battle settlement.
pub(super) fn physical(d:&Driver,q:&Value)->Value{
    let mut live=d.clone();let mut f=live.observe();let mut rows=vec![];
    for x in q["check"].as_array().unwrap(){
        let i=x.as_u64().unwrap()as usize;
        let v=f.view();assert!(v.masked.is_none());
        let b=v.combat.unwrap();
        rows.push(json!([i,format!("{:?}",v.menu[i]),b]));
        let item=live.step(&f,i);
        let r=live.environment().cd_native();
        if item.is_err()||r.phase()!=Phase::Combat||r.combat.is_none()||r.is_over(){
            return json!({"rows":rows,"end":mark(r),"phase":format!("{:?}",r.phase())})
        }
        f=item.unwrap();
    }
    json!({"rows":rows,"end":null,"board":f.view().combat})
}
