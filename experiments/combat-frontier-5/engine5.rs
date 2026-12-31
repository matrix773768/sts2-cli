//! W-safe parity scheduler. The native Driver owns the world, this module owns
//! the ordered frontier. A paid edge either yields another public observation
//! or stops here. The conditional service never hands a sampled queue back.
use super::*;
use std::{collections::VecDeque,rc::Rc};

pub(super) fn submit(items:&[Value],i:usize,table:&CardTable)->(VecDeque<usize>,Value){
    let route:VecDeque<_>=items[i]["actions"].as_array().unwrap().iter()
        .map(|x|x.as_u64().unwrap() as usize).collect();
    assert!(!route.is_empty());
    let mut certificate=items[i]["end"].clone();
    table.expand(&mut certificate);
    (route,certificate)
}

// Demand parameters live in the generator only. Admission still requires a
// normal paid terminal / C. The following EndTurn tests the option to stop,
// it doesn't transfer unused energy. No claim about unrevealed triggers.
fn incoming(v:View)->i32{
    v.combat.unwrap().enemies.iter().filter(|e|e.hp>0)
        .filter_map(|e|e.attack).map(|(d,n)|(d*n as i32).max(0)).sum()
}
fn reserve(v:View, floor:i32, round:i32, path:&[usize])->Option<(usize,Value)>{
    let b=v.combat?;
    if b.choice.is_some() || b.round as i32!=round || b.energy<floor{return None}
    let threat=incoming(v);
    if threat<=0 || b.block<threat{return None}
    let end=v.menu.iter().position(|m|*m==EndTurn)?;
    if v.masked==Some(end){return None}
    let spend:Vec<_>=v.menu.iter().enumerate().filter_map(|(i,x)|match *x {
        PlayCard{hand_idx,..} if v.masked!=Some(i) && (1..=b.energy).contains(&b.hand[hand_idx].cost)=>Some(i),
        _=>None
    }).collect();
    if spend.is_empty(){return None}
    Some((end,json!({"path":path,"attack":threat,"block":b.block,"energy":b.energy,
        "hp":b.hp,"end":end,"spend":spend,"hand":b.hand})))
}
pub(super) fn generate(root:&Driver, prior:&[usize], salt:u64, limit:usize, floor:i32,
                       detail:bool, log:&mut Value)->OpenMenu{
    let clock=Instant::now();
    let mut out=OpenMenu::default();
    let mut shell=Driver::from_environment(root.environment().search_copy(salt));
    let frame=shell.observe();
    let view=frame.view();
    let ranked=all_ranked(view,prior);
    let start=view.combat.unwrap();
    let round=start.round as i32;
    let eligible=floor>0 && start.choice.is_none() && incoming(view)>start.block;
    let mut checks=0u64;
    let mut ns=0u64;
    let mut requests=vec![];
    let mut trail=vec![];
    out.legal=view.menu.len()-usize::from(view.masked.is_some());
    out.admitted=ranked.len();
    let parent=Rc::new((shell,frame));
    let mut queue=VecDeque::new();
    for (rank,&next) in ranked.iter().enumerate(){
        queue.push_back(Frontier{parent:parent.clone(),path:vec![],next,reference:rank==0,rank,local:[0,0]});
    }
    let mut exact:Vec<Option<sts2_core::CombatState>>=vec![];
    por::cost(0,clock);
    while out.transitions<limit {
        let clock=Instant::now();
        let Some(node)=queue.pop_front() else {break};
        let (mut branch,mut frame)=match Rc::try_unwrap(node.parent){
            Ok((driver,f))=>(driver,BranchFrame::Owned(f)),
            Err(shared)=>(shared.0.clone(),BranchFrame::Shared(shared)),
        };
        por::cost(1,clock);
        let mut actions=node.path;
        let mut next=node.next;
        let reference=node.reference;
        out.root_tried+=usize::from(actions.is_empty());
        out.attempts+=1;
        let mut state=None;
        let mut end=None;
        let stop;
        por::pin(frame.frame().view(),next,reference);
        loop {
            let before=frame.frame();
            let Some(local)=(0..before.view().menu.len()).find(|&i|before.native_index(i)==Some(next))
                else{out.invalid+=1;stop="illegal";break};
            out.pending_visits+=usize::from(before.view().combat.is_some_and(|b|b.choice.is_some()));
            let original=next;
            let binding=||audit_binding(before.view(),original);
            let bound=Some(binding());
            actions.push(next);
            out.transitions+=1;
            if detail{trail.push(json!({"n":out.transitions,"path":actions,"binding":bound,
                "before":before.view().combat,"mask":before.view().masked,"order":format!("{:?}",before.view().menu)}));}
            // @H2_PAID_BOUNDARY@
                    let clock=Instant::now();
                    let order=light::rank(after.view(),3,&actions);
                    por::paid(if reference{3}else{4},false,0,0,por::ns(clock));
                    if order.is_empty(){out.invalid+=1;stop="no_legal";break}
                    let count=(order.len()-1).min(limit.saturating_sub(queue.len()));
                    out.budget+=order.len()-1-count;
                    let mut promote=None;
                    if eligible{
                        let clock=Instant::now();
                        checks+=1;
                        if let Some((i,mut proof))=reserve(after.view(),floor,round,&actions){
                            let pos=order.iter().position(|&n|n==i);
                            if matches!(pos,Some(k) if k>0 && k<=count){promote=Some(i)}
                            proof["rank"]=json!(pos);
                            proof["promoted"]=json!(promote.is_some());
                            proof["paid"]=json!(out.transitions);
                            requests.push(proof);
                        }
                        ns+=por::ns(clock);
                    }
                    if detail{trail.push(json!({"path":actions,"order":order,"after":after.view().combat,"siblings":count}));}
                    frame=if count==0{BranchFrame::Owned(after)}else{
                        let clock=Instant::now();
                        let shared=Rc::new((branch.clone(),after));
                        por::cost(1,clock);
                        let clock=Instant::now();
                        for (i,&other) in order.iter().take(count+1).enumerate().skip(1){
                            let item=Frontier{parent:shared.clone(),path:actions.clone(),next:other,
                                reference:false,rank:node.rank,local:[i as i32,node.local[1]+1]};
                            if promote==Some(other){queue.push_front(item)}else{queue.push_back(item)}
                        }
                        por::cost(7,clock);
                        BranchFrame::Shared(shared)
                    };
                    next=order[0];
                }
            }
        }
        por::forget();
        *out.stops.entry(stop).or_insert(0)+=1;
        if reference{out.reference_stop=stop;}
        if detail||floor>0{trail.push(json!({"route":actions,"stop":stop,"paid":out.transitions}));}
        if let Some(value)=end{
            out.reference|=reference;
            let clock=Instant::now();
            let mut ambiguous=false;
            let dup=out.choices.iter().enumerate().position(|(i,row)|{
                if row["end"]!=value{return false}
                ambiguous=true;
                state.is_some() && exact[i]==state
            });
            por::cost(4,clock);
            if detail||floor>0{trail.last_mut().unwrap()["duplicate"]=json!(dup);}
            if dup.is_some(){out.duplicates+=1;continue}
            out.uncertain+=usize::from(ambiguous);
            out.terminal+=usize::from(state.is_none());
            exact.push(state);
            out.choices.push(json!({"actions":actions,"end":value,"rank":node.rank,"reference":reference}));
        }
    }
    out.frontier_pending+=queue.iter().filter(|n|n.parent.1.view().combat.is_some_and(|b|b.choice.is_some())).count();
    out.budget+=queue.len();
    if out.choices.len()>=2 && FUTURE_ON.with(|x|x.get()){
        out.mechanism_packets=exact.iter().map(|s|s.as_ref().map(probe_packet).unwrap_or(Value::Null)).collect();
    }
    *log=json!({"ranked":ranked,"trace":trail,"floor":floor,"eligible":eligible,
        "checks":checks,"query_ns":ns,"witnesses":requests});
    out
}

// Conditional displacements are one-step commitments. An unanswered free
// challenge must not erase a first-action override or turn a sample into C.
pub(super) fn arbitrate(a:&Assets,f:&Features,r:&Rules,net:&Policy,job:&Value,d:&Driver,v:View,
    base:usize,ranked:&[usize],step:usize,entry:usize,room:&str,log:&mut Value,
    menu:&[Value],reference:bool,free:bool,native:&mut usize,q:&mut VecDeque<usize>,end:&mut Value){
    if free && q.is_empty() && log["legal"].as_u64().unwrap()>1{
        assert_eq!(base,*native);
        let clock=Instant::now();
        *native=por::compare(a,f,r,net,job,d,v,base,ranked,step,entry,room,log);
        log["por_decision"]=json!(*native);
        por::cost(3,clock);
    }
    if let Some(&lead)=q.front(){
        let sure=menu.iter().any(|x|x["end"]["terminal"]==true && x["end"]["hp"].as_i64().unwrap_or(0)>0);
        if reference && menu.len()>=2 && !sure{
            let clock=Instant::now();
            let other=por::challenge::contest(a,f,r,net,job,d,v,lead,ranked,step,entry,room,log);
            por::cost(6,clock);
            if other!=lead{
                let old=log.as_object_mut().unwrap().remove("chosen").unwrap();
                log["score_only"]=old.clone();log["por_replaced"]=old;
                log["por_decision"]=json!(other);
                q.clear();*end=Value::Null;*native=other;
            }
        }
    }
    log["f5"]["commit"]=if q.is_empty(){json!([*native])}else{json!(q)};
}
