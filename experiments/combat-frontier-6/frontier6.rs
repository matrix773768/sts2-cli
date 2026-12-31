//! Current-turn public frontier. Policy messages contain no carrier or actual RNG.
//! A route stops at or before the first open-search barrier. A conditional
//! continuation is a price observation only and cannot be queued.
use super::*;
use std::collections::VecDeque;
use std::cell::RefCell;
#[derive(Default)]
struct Reach {
    enabled:bool,
    initial:i32,
    turn:u32,
    active:usize,
    moves:Vec<Value>,
}
thread_local!{
    static FRONT:RefCell<Reach>=RefCell::new(Reach::default());
    static BOUND:RefCell<Option<Value>>=const{RefCell::new(None)};
}
fn incoming(v:View)->i32{
    v.combat.unwrap().enemies.iter().filter(|e|e.hp>0)
        .filter_map(|e|e.attack).map(|(d,n)|(d*n as i32).max(0)).sum()
}
pub(super) fn begin(v:View,pc:&Value,base:usize)->usize{
    assert_eq!(base,192);
    let b=v.combat.unwrap();
    let cfg=&pc["f6"];
    let limit=cfg["limit"].as_u64().unwrap_or(192)as usize;
    assert!((192..=3072).contains(&limit));
    FRONT.with_borrow_mut(|x|*x=Reach{enabled:cfg["mode"].as_u64().unwrap_or(0)>0,
        initial:incoming(v)-b.block,turn:b.round,..Default::default()});
    limit
}
pub(super) fn visit(v:View,path:&[usize],order:&[usize],edge:usize){
    FRONT.with_borrow_mut(|x|{
        if !x.enabled{return}
        let b=v.combat.unwrap();
        x.active+=1;
        if x.initial<=0 || b.round!=x.turn || b.choice.is_some() || b.energy<=0{return}
        let need=incoming(v);
        if need>b.block{return}
        let Some(&stop)=order.iter().find(|&&i|v.menu[i]==EndTurn)else{return};
        let spend:Vec<_>=order.iter().copied().filter(|&i|
            matches!(v.menu[i],PlayCard{hand_idx,..} if (1..=b.energy).contains(&b.hand[hand_idx].cost))).take(3).collect();
        if spend.is_empty(){return}
        x.moves.push(json!({"path":path,"attack":need,"block":b.block,"energy":b.energy,
            "hp":b.hp,"stop":stop,"spend":spend,"edge":edge}));
    });
}
fn observe_c(s:&sts2_core::CombatState,mark:i32,_:bool){
    if mark== -12{BOUND.with_borrow_mut(|x|if x.is_none(){*x=Some(json!(spire_engine::public::boundary_board(s)))})}
}
fn view_at(v:View)->Value{
    if let Some(b)=v.combat{
        json!({"hp":b.hp,"round":b.round,"energy":b.energy,"block":b.block,"attack":incoming(v),
            "enemies":b.enemies.iter().map(|e|(&e.kind,e.hp,e.attack)).collect::<Vec<_>>(),
            "hand":b.hand.iter().map(|c|(&c.kind,c.cost)).collect::<Vec<_>>(),
            "top":b.top.iter().map(|c|&c.kind).collect::<Vec<_>>(),"powers":b.powers,
            "potions":b.potions,"pending":b.choice.is_some(),"legal":v.menu.len()-usize::from(v.masked.is_some())})
    }else{Value::Null}
}
// All samples start at the same *public* state, but take each candidate's own
// transitions before the draw. Enumerate small initial piles without conditioning
// the policy on their order. Streamed RNG outside that pile remains sampled.
fn sample(base:&Driver,view:View,word:&[usize],key:u64,perm:Option<(usize,usize)>,detail:bool)->Value{
    let mut env=base.environment().paired_world(key);
    if let Some((n,i))=perm{env.f6_permutation(n,i);}
    let mut d=Driver::from_environment(env);
    let mut frame=d.observe();
    if frame.view().combat!=view.combat || frame.view().menu!=view.menu || frame.view().masked!=view.masked {
        return json!({"error":"public"})
    }
    let mut played=Vec::new();
    let mut trace=Vec::new();
    let mut post=Value::Null;
    let mut rechoice=Value::Null;
    for t in 0..64{
        let v=frame.view();
        let i=if t<word.len(){word[t]}else{
            let order=por::rank(v,6,&[]);
            if order.is_empty(){return json!({"error":"no continuation"})}
            order[0]
        };
        if v.masked==Some(i){return json!({"error":"mask"})}
        let Some(local)=(0..v.menu.len()).find(|&k|frame.native_index(k)==Some(i))else{
            return json!({"error":"binding"})
        };
        if detail || t==word.len(){let row=json!({"index":i,"binding":audit_binding(v,i),"pre":view_at(v)});
            if t==word.len(){rechoice=row.clone()}
            if detail{trace.push(row)}
        }
        played.push(i);
        BOUND.with_borrow_mut(|x|*x=None);
        sts2_core::combat_loop::REP9B_PRE_DRAW.with(|x|x.set(Some(observe_c)));
        let result=d.step(&frame,local);
        sts2_core::combat_loop::REP9B_PRE_DRAW.with(|x|x.set(None));
        let bound=BOUND.with_borrow_mut(|x|x.take());
        let Ok(next)=result else{return json!({"error":"native"})};
        let v=next.view();
        let ended=v.combat.is_none() || d.environment().outcome().is_some();
        if t+1==word.len() && !ended{post=view_at(v)}
        if ended || bound.is_some(){
            if t+1<word.len(){return json!({"error":"crossed boundary"})}
            let settled=if ended{
                Some(if d.environment().outcome()==Some(Outcome::Death){0}else{hp(v)})
            }else{None};
            return json!({"bound":bound,"settled":settled,"handoff":post,"second":rechoice,
                "after":view_at(v),"played":played,"trace":trace})
        }
        frame=next;
    }
    json!({"error":"horizon"})
}
// Diagnostics only. No C boundary override or stream from nomination.
// One public rule after the entire segment, including on newly revealed choices.
fn rollout(base:&Driver,view:View,path:&[usize],ticket:u64)->Value{
    let mut d=Driver::from_environment(base.environment().paired_world(ticket));
    let mut frame=d.observe();
    assert!(frame.view().combat==view.combat && frame.view().menu==view.menu);
    let mut tape=vec![];
    let mut potions=0;
    for t in 0..360{
        let v=frame.view();
        let i=if t<path.len(){path[t]}else{
            let order=por::rank(v,6,&[]);
            if order.is_empty(){break}
            order[0]
        };
        assert_ne!(v.masked,Some(i));
        let local=(0..v.menu.len()).find(|&k|frame.native_index(k)==Some(i)).unwrap();
        if audit_binding(v,i)["kind"]=="potion"{potions+=1}
        tape.push(i);
        let Ok(next)=d.step(&frame,local)else{break};
        let v=next.view();
        if v.combat.is_none() || d.environment().outcome().is_some(){
            assert!(tape.len()>=path.len());
            let won=d.environment().outcome()!=Some(Outcome::Death);
            return json!({"hp":if won{hp(v)}else{0},"won":won,"potions":potions,"tape":tape})
        }
        frame=next;
    }
    json!({"error":"unresolved","tape":tape})
}
fn ask(msg:Value)->Value{
    por::request(json!({"por_eval":[],"frontier6":msg}))
}
pub(super) fn choose(d:&Driver,v:View,pc:&Value,step:usize,log:&mut Value,options:&[Value],
    table:&CardTable,native:&mut usize,q:&mut VecDeque<usize>,expected:&mut Value){
    let state=FRONT.with_borrow_mut(std::mem::take);
    if !state.enabled{return}
    let cfg=&pc["f6"];
    let b=v.combat.unwrap();
    let old:Vec<_>=if q.is_empty(){vec![*native]}else{q.iter().copied().collect()};
    let mut receipt=json!({"commit":old,"active":state.active,"offers":0});
    if v.menu.len()-usize::from(v.masked.is_some())<2{
        receipt["outcome"]=json!("single");log["f6"]=receipt;return
    }
    let timer=Instant::now();
    let paths:Vec<_>=options.iter().map(|item|&item["actions"]).collect();
    let msg=json!({"type":"menu","old":old,"step":step,"frontier":state.moves,"board":b,
        "prefixes":log["prefixes"],"routes":paths,"ranked":log["f5"]["ranked"],
        "actions":v.menu.iter().enumerate().map(|(i,_)|audit_binding(v,i)).collect::<Vec<_>>()});
    let reply=ask(msg);
    let words:Vec<Vec<usize>>=serde_json::from_value(reply["words"].clone()).unwrap();
    assert!(!words.is_empty() && words[0]==old && words.len()<=16);
    let mut best=0;
    receipt["offer"]=reply.clone();
    receipt["offers"]=json!(words.len());
    receipt["menu_ns"]=json!(por::ns(timer));
    if words.len()>1 || reply["inspect"]==true{
        let t=Instant::now();
        let count=cfg["samples"].as_u64().unwrap()as usize;
        assert!((1..=32).contains(&count));
        let n:usize=b.bag.iter().map(|x|x.1).sum();
        let per=if n==2{2}else if n==3{6}else{1};
        let total=count.div_ceil(per)*per;
        let keys:Vec<_>=(0..total).map(|i|cfg["key"].as_u64().unwrap()
            .wrapping_add((step as u64)*100003+(i/per)as u64*1794329)).collect();
        let mut raw=vec![];
        for word in &words{
            assert!(!word.is_empty());
            for event in log["prefixes"].as_array().unwrap(){
                if let Some(pre)=event["prefix"].as_array(){
                    if word.len()>pre.len()+1 && word[pre.len()]as u64==event["reveal_action"].as_u64().unwrap(){
                        assert_ne!(json!(&word[..pre.len()]),event["prefix"],"overcommitted")
                    }
                }
            }
            let samples:Vec<_>=keys.iter().enumerate().map(|(j,&key)|
                sample(d,v,word,key,(per>1).then_some((n,j%per)),cfg["detail"]==true)).collect();
            raw.push(samples);
        }
        receipt["sample_ns"]=json!(por::ns(t));receipt["keys"]=json!(keys);receipt["perm"]=json!(per);
        let t=Instant::now();
        let z=ask(json!({"type":"price","samples":raw,"deck":v.run.deck}));
        best=z["pick"].as_u64().unwrap()as usize;
        assert!(best<words.len());
        receipt["price_ns"]=json!(por::ns(t));
        receipt["price"]=z;
        if cfg["detail"]==true{receipt["traces"]=json!(raw)}
    }
    if cfg["fixed"]==true{
        // Offline shadow only. Attach terminal values but never use them to decide.
        receipt["shadow"]=json!(best);
        if let Some(plan)=reply["offline"].as_object(){
            let pool:Vec<Vec<usize>>=serde_json::from_value(plan["joint"].clone()).unwrap();
            let tickets:Vec<u64>=serde_json::from_value(plan["keys"].clone()).unwrap();
            let begin=Instant::now();
            let results:Vec<Vec<Value>>=pool.iter().map(|a|tickets.iter().map(|&k|rollout(d,v,a,k)).collect()).collect();
            receipt["terminal_ns"]=json!(por::ns(begin));
            receipt["offline"]=json!(results);
        }
        best=0;
    }else{assert!(reply.get("offline").is_none())}
    if best>0{
        let path=&words[best];
        let pos=options.iter().position(|x|x["actions"]==json!(path));
        *expected=Value::Null;
        if let Some(i)=pos{
            *expected=options[i]["end"].clone();table.expand(expected);
        }
        *q=path.iter().copied().collect();
        *native=path[0];
    }
    receipt["commit"]=json!(words[best]);
    receipt["pick"]=json!(best);
    log["f6"]=receipt;
}
