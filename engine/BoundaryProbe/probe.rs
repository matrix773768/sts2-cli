use sts2_core::{Action as ProbeAction, CardUid, CombatState, StepResult};
use std::{cell::{Cell, RefCell}, collections::BTreeMap, panic::{catch_unwind, AssertUnwindSafe}};

thread_local! {
    static PROBE_ON: Cell<bool> = const {Cell::new(false)};
    static HIST_ENABLED: Cell<bool> = const {Cell::new(false)};
    static HIST_PACKETS: RefCell<Vec<Value>> = const {RefCell::new(Vec::new())};
    static ATTACK_SUM: RefCell<BTreeMap<Vec<(bool,Option<(i32,u8)>)>,Option<i32>>> = RefCell::new(BTreeMap::new());
    static SHARED_HITS: Cell<usize> = const {Cell::new(0)};
}

fn reset_projections() {
    ATTACK_SUM.with(|m|m.borrow_mut().clear());
    SHARED_HITS.with(|n|n.set(0));
}

fn announced_damage(b:&spire_engine::public::Board)->Option<i32> {
    let signature:Vec<_>=b.enemies.iter().filter(|e|e.hp>0)
        .map(|e|(e.intent.as_ref().map_or(true,|i|i.contains("Attack")),e.attack)).collect();
    ATTACK_SUM.with(|cache|{
        let mut sums=cache.borrow_mut();
        if let Some(found)=sums.get(&signature) {
            SHARED_HITS.with(|n|n.set(n.get()+1));
            return *found;
        }
        let mut total=Some(0);
        for (unknown,attack) in &signature {
            if let Some((d,h))=attack {total=total.map(|s|s+(*d).max(0)*i32::from(*h));}
            else if *unknown {total=None;}
        }
        sums.insert(signature,total);total
    })
}

// These unwind payloads remain local to the speculative clone, including on failure.
struct BeforeDraw(CombatState, usize, bool);
struct NextBoundary(CombatState);
fn before_draw(s: &CombatState, n: i32, side: bool) {
    if n >= 0 {std::panic::resume_unwind(Box::new(BeforeDraw(s.clone(),n as usize,side)));}
}
fn next_boundary(s: &CombatState, marker:i32, _:bool) {
    if marker == -12 {std::panic::resume_unwind(Box::new(NextBoundary(s.clone())));}
}
type Tap = fn(&CombatState,i32,bool);
fn guarded<T>(tap:Option<Tap>, f:impl FnOnce()->T) -> std::thread::Result<T> {
    let previous=sts2_core::combat_loop::REP9B_PRE_DRAW.with(|c|c.replace(tap));
    let open=sts2_core::REP12_OPEN.with(|c|c.replace(false));
    let spec=sts2_core::REP12_SPECULATIVE.with(|c|c.replace(true));
    let result=catch_unwind(AssertUnwindSafe(f));
    sts2_core::REP12_SPECULATIVE.with(|c|c.set(spec));
    sts2_core::REP12_OPEN.with(|c|c.set(open));
    sts2_core::combat_loop::REP9B_PRE_DRAW.with(|c|c.set(previous));
    result
}
fn unavailable(reason:&str)->Value {
    json!({"approx":true,"missing":reason,"transitions":if reason=="post_draw_setup" {2}else{1}})
}
fn approx_terminal(s:&CombatState)->Value {
    // Core-only settlement precedes run-manager victory healing.
    json!({"terminal":true,"hp":if s.player_won {s.player.current_hp.max(0)}else{0}})
}
fn compact_delta(board:Value, base:&Value)->Value {
    if board["terminal"]==true{return board;}
    let delta=board.as_object().unwrap().iter().filter(|(key,x)|base.get(*key)!=Some(*x))
        .map(|(key,x)|(key.clone(),x.clone())).collect();
    Value::Object(delta)
}
fn settle(s:&CombatState,base:&Value,transitions:&mut usize)->(Value,&'static str) {
    if s.is_over{return (approx_terminal(s),"core_terminal");}
    let mut clone=s.clone();
    *transitions+=1;
    let advanced=guarded(Some(next_boundary),||sts2_core::apply(&mut clone,ProbeAction::EndTurn));
    if let Err(ref stop)=advanced {
        if let Some(next)=stop.downcast_ref::<NextBoundary>() {
            return (compact_delta(json!(spire_engine::public::boundary_board(&next.0)),base),"native_next_c");
        }
    } else if clone.is_over {return (approx_terminal(&clone),"core_terminal");}
    // An unknown roll/choice may prevent a deterministic next C. Use only announced damage
    // from the pre-end public board; next intents and their magnitude are explicitly missing.
    let mut b=spire_engine::public::boundary_board(s);
    let Some(incoming)=announced_damage(&b) else{return (Value::Null,"unknown_attack");};
    for e in &mut b.enemies {
        e.previous_intent=e.intent.take();e.visible_intents.clear();e.attack=None;e.consecutive=0;
    }
    b.hp=(b.hp-(incoming-b.block).max(0)).max(0);
    if b.hp==0{return (json!({"terminal":true,"hp":0}),"announced_death");}
    b.round+=1;b.turn+=1;b.phase="PlayerTurnStart".into();b.block=0;
    (compact_delta(json!(b),base),"announced_only")
}
#[derive(Clone)]
struct Group { uid:CardUid, known:bool, middle:usize, discard:usize }
fn probe_packet(c:&CombatState)->Value {
    let hits_before=SHARED_HITS.with(|n|n.get());
    let mut start=c.clone();
    let result=guarded(Some(before_draw),||sts2_core::combat_loop::start_player_turn(&mut start));
    let prepared=match result {
        Err(ref stop)=>stop.downcast_ref::<BeforeDraw>(),
        Ok(_)=>None,
    };
    let Some(BeforeDraw(pre,n,side))=prepared else{return unavailable("setup_reveal_or_choice");};
    let mut ready=pre.clone();
    if !matches!(guarded(None,||sts2_core::combat_loop::engine_resume_draw(&mut ready,0,*side)),Ok(StepResult::Advanced)) ||
        ready.pending_choice.is_some() || ready.is_over {return unavailable("post_draw_setup");}
    let p=&ready.player;
    let mut remaining=(*n).min(sts2_core::cards::HAND_LIMIT.saturating_sub(p.hand.len()));
    let mut groups:BTreeMap<spire_engine::public::CardFact,Group>=BTreeMap::new();
    let mut add=|uid:CardUid,zone:u8| {
        let key=spire_engine::public::card(&ready,uid);
        let g=groups.entry(key).or_insert(Group{uid,known:false,middle:0,discard:0});
        if zone==0 {g.known=true;g.uid=uid;}
        if zone==1 {g.middle+=1;}
        if zone==2 {g.discard+=1;}
    };
    for &u in &p.hand {add(u,0);}
    let top:Vec<_>=p.pinned_top.iter().filter(|u|p.draw.contains(u)).copied().collect();
    let bottom:Vec<_>=p.pinned_bottom.iter().filter(|u|p.draw.contains(u)).copied().collect();
    for &u in top.iter().take(remaining){add(u,0);}
    remaining=remaining.saturating_sub(top.len());
    let middle=p.draw.len().saturating_sub(top.len()+bottom.len());let take_middle=remaining.min(middle);
    if take_middle>0 {
        // Iterate an unordered multiset; sort indistinguishable representatives by stable ID.
        let mut unknown:Vec<_>=p.draw.iter().filter(|u|!top.contains(u)&&!bottom.contains(u)).copied().collect();
        unknown.sort_by_key(|u|u.0.get());
        for u in unknown {add(u,1);}
    }
    remaining-=take_middle;
    for &u in bottom.iter().take(remaining){add(u,0);}
    remaining=remaining.saturating_sub(bottom.len());
    let discard=p.discard.len();let take_discard=remaining.min(discard);
    if take_discard>0 {for &u in &p.discard {add(u,2);}}
    let mut groups:Vec<_>=groups.into_iter().collect();
    groups.sort_by_key(|(k,g)|std::cmp::Reverse((g.known,k.damage.max(k.block),g.middle+g.discard)));
    let base=json!(spire_engine::public::boundary_board(c));
    let mut transitions=2;
    let (pass,mode)=settle(&ready,&base,&mut transitions);
    let mut entries=vec![];let mut prepared_cards=vec![];
    let total=groups.len();
    for (k,g) in groups.into_iter().take(4) {
        let mut one=ready.clone();let player=&mut one.player;
        if !player.hand.contains(&g.uid){
            player.draw.retain(|u|*u!=g.uid);player.discard.retain(|u|*u!=g.uid);
            player.pinned_top.retain(|u|*u!=g.uid);player.pinned_bottom.retain(|u|*u!=g.uid);
            player.hand.push(g.uid);
        }
        let pos=player.hand.iter().position(|u|*u==g.uid).unwrap();
        let actions:Vec<_>=sts2_core::legal_actions(&one).into_iter().filter(|a|matches!(a,ProbeAction::PlayCard{hand_index,..} if *hand_index as usize==pos)).collect();
        entries.push(json!({"card":k.kind,"level":k.level,"known":g.known,"middle":g.middle,"discard":g.discard,"legal":actions.len(),"outcomes":[]}));
        prepared_cards.push((one,actions));
    }
    let mut attempts=0;let mut fail=0;
    // Interleave targets across cards so one many-enemy target menu cannot consume the budget.
    for rank in 0..8 {
        for (i,(basis,acts)) in prepared_cards.iter().enumerate() {
            if attempts>=8 {break;}
            let Some(action)=acts.get(rank) else{continue;};
            attempts+=1;transitions+=1;
            let mut s=basis.clone();
            let result=guarded(None,||sts2_core::apply(&mut s,action.clone()));
            let target=match action {ProbeAction::PlayCard{target,..}=>*target,_=>None};
            let (delta,method)=match result {
                Ok(StepResult::Advanced|StepResult::CombatWon|StepResult::CombatLost) if s.pending_choice.is_none()=>settle(&s,&base,&mut transitions),
                _=>(Value::Null,"card_reveal_or_choice"),
            };
            if delta.is_null(){fail+=1;}
            entries[i]["outcomes"].as_array_mut().unwrap().push(json!([target,method,delta]));
        }
    }
    json!({"approx":true,"draw":n,"bag":[middle,take_middle],"shuffle":[discard,take_discard],
           "top":top.len(),"retained":p.hand.len(),"types":total,"groups":entries,"pass":[mode,pass],
           "attempts":attempts,"failed":fail,"transitions":transitions,"shared_attack_hits":SHARED_HITS.with(|n|n.get())-hits_before})
}

