//! Read-only mechanism sidecars from a sanitized copy of a public C boundary.
use super::*;
use spire_engine::public::{self, Board, CardFact};
use std::cell::{Cell, RefCell};
use std::collections::BTreeMap;
use std::panic::{catch_unwind, AssertUnwindSafe};
use sts2_core::{Action, CardUid, CombatState, StepResult};

thread_local! {
    pub(super) static FUTURE_ON: Cell<bool> = const { Cell::new(false) };
    pub(super) static HIST_ENABLED: Cell<bool> = const { Cell::new(false) };
    pub(super) static HIST_PACKETS: RefCell<Vec<Value>> = const { RefCell::new(Vec::new()) };
    static TAPE_ROWS: RefCell<Vec<Value>> = const { RefCell::new(Vec::new()) };
    static DRAW_ROWS: RefCell<Vec<i32>> = const { RefCell::new(Vec::new()) };
    static PERTURB: Cell<bool> = const { Cell::new(false) };
}

const TYPES: usize = 4;
const TARGETS: usize = 8;

struct BeforeDraw(CombatState, i32, bool);
type Tap = fn(&CombatState, i32, bool);

fn before_draw(state: &CombatState, draw: i32, side: bool) {
    if draw >= 0 {
        std::panic::resume_unwind(Box::new(BeforeDraw(state.clone(), draw, side)));
    }
}

fn guarded<T>(tap: Option<Tap>, f: impl FnOnce() -> T) -> std::thread::Result<T> {
    let previous = sts2_core::combat_loop::REP9B_PRE_DRAW.with(|flag| flag.replace(tap));
    let open = sts2_core::REP12_OPEN.with(|flag| flag.replace(false));
    let speculative = sts2_core::REP12_SPECULATIVE.with(|flag| flag.replace(true));
    let known = sts2_core::REP12_KNOWN.with(|flag| flag.replace(0));
    let result = catch_unwind(AssertUnwindSafe(f));
    sts2_core::REP12_KNOWN.with(|flag| flag.set(known));
    sts2_core::REP12_SPECULATIVE.with(|flag| flag.set(speculative));
    sts2_core::REP12_OPEN.with(|flag| flag.set(open));
    sts2_core::combat_loop::REP9B_PRE_DRAW.with(|flag| flag.set(previous));
    result
}

fn reason(unwind: &(dyn std::any::Any + Send)) -> &'static str {
    match unwind.downcast_ref::<&str>() {
        Some(&"rep12-draw") => "unknown_draw",
        Some(&"rep12-chance") => "unknown_rng",
        _ => "native_exception",
    }
}

fn miss(pool: usize, copies: usize, draw: usize) -> f64 {
    (0..draw).fold(1., |p,n| p * (pool-copies).saturating_sub(n) as f64 / (pool-n) as f64)
}

struct Group {
    uid: CardUid,
    source: u8,
    retained: usize,
    top: usize,
    bottom: usize,
    mid: usize,
    discard: usize,
}

impl Group {
    fn observe(&mut self, uid: CardUid, zone: u8) {
        if zone < self.source || (zone == self.source && uid.0.get() < self.uid.0.get()) {
            self.uid=uid;
            self.source=zone;
        }
        match zone {
            0 => self.retained+=1,
            1 => self.top+=1,
            2 => self.bottom+=1,
            3 => self.mid+=1,
            _ => self.discard+=1,
        }
    }
}

fn power_delta(a: &[(String,i32)], b: &[(String,i32)]) -> Vec<(String,i32)> {
    let mut changes: BTreeMap<&str,i32> = BTreeMap::new();
    for (k,n) in a { *changes.entry(k).or_default() -= n; }
    for (k,n) in b { *changes.entry(k).or_default() += n; }
    changes.into_iter().filter(|(_,n)| *n!=0).map(|(k,n)|(k.to_owned(),n)).collect()
}

fn zone_delta(before:&Board,after:&Board) -> (Vec<Value>,Vec<Value>) {
    let mut changed=Vec::new();
    let mut order=Vec::new();
    for (name,a,b) in [("hand",&before.hand,&after.hand),("discard",&before.discard,&after.discard),
                       ("exhaust",&before.exhaust,&after.exhaust),("play",&before.play,&after.play),
                       ("top",&before.top,&after.top),("bottom",&before.bottom,&after.bottom)] {
        if a==b { continue; }
        let mut rows:BTreeMap<&CardFact,i32>=BTreeMap::new();
        for card in a { *rows.entry(card).or_default() -= 1; }
        for card in b { *rows.entry(card).or_default() += 1; }
        for (card,n) in rows { if n!=0 { changed.push(json!([name,card,n])); } }
        if name=="top" || name=="bottom" {
            order.push(json!([name,b]));
        }
    }
    if before.bag!=after.bag {
        let mut rows:BTreeMap<&CardFact,i32>=BTreeMap::new();
        for (c,n) in &before.bag { *rows.entry(c).or_default()-=*n as i32; }
        for (c,n) in &after.bag { *rows.entry(c).or_default()+=*n as i32; }
        for (c,n) in rows { if n!=0 { changed.push(json!(["bag",c,n])); } }
    }
    (changed,order)
}

fn enemy_pairs(before:&CombatState,after:&CombatState, a:&Board,b:&Board) -> Option<(Vec<Value>,Vec<Value>)> {
    if before.enemy_uids.len()!=a.enemies.len() || after.enemy_uids.len()!=b.enemies.len() {return None;}
    let mut rows=Vec::new();
    for (idx,enemy) in a.enemies.iter().enumerate() {
        let old_uid=before.enemy_uids[idx];
        let changed=after.enemy_uids.iter().position(|&id|id==old_uid).map(|i|&b.enemies[i]);
        let zero=Vec::new();
        let hp=changed.map_or(0,|e|e.hp);
        let block=changed.map_or(0,|e|e.block);
        rows.push(json!({"slot":idx,"hp":hp-enemy.hp,"block":block-enemy.block,"remaining_hp":hp,
            "alive":hp>0,"alive_change":i32::from(hp>0)-i32::from(enemy.hp>0),"removed":changed.is_none(),
            "powers":power_delta(&enemy.powers,changed.map_or(&zero,|e|&e.powers))}));
    }
    let spawned=after.enemy_uids.iter().zip(&b.enemies).filter_map(|(id,e)|(!before.enemy_uids.contains(id)).then(||json!(e))).collect();
    Some((rows,spawned))
}

fn effect(common:&CombatState, baseline:&Board, inserted:&Board, after:&CombatState) -> Option<Value> {
    let board=public::board(after);
    let (enemies,spawned)=enemy_pairs(common,after,baseline,&board)?;
    let (zones,order)=zone_delta(inserted,&board);
    Some(json!({"player":[board.hp-baseline.hp,board.block-baseline.block,board.energy-baseline.energy,
                           i32::from(board.stars)-i32::from(baseline.stars),board.max_hp-baseline.max_hp],
        "power":power_delta(&baseline.powers,&board.powers),"enemies":enemies,"spawned":spawned,"zones":zones,"order":order,
        "ended":if after.is_over {Some(if after.player_won {"win"}else{"death"})}else{None}}))
}

pub(super) fn probe_packet(boundary:&CombatState) -> Value {
    let prepare_time=Instant::now();
    let mut start=boundary.clone();
    start.run_rng=sts2_core::run_rng_set::RunRngSet::new_for(start.game_version,0);
    sts2_core::blindfold::belief_root(&mut start,129);
    let before=guarded(Some(before_draw),||sts2_core::combat_loop::start_player_turn(&mut start));
    let stop=match &before {
        Err(stop) => stop.downcast_ref::<BeforeDraw>(),
        Ok(_) => None,
    };
    let Some(BeforeDraw(pre,n,side))=stop else {
        let code=match before { Ok(StepResult::PendingChoice)=>"setup_choice",Err(ref e)=>reason(&**e),_=>"setup_without_draw" };
        return json!({"approx":true,"missing":code,"groups":[],"transitions":1,"times":[prepare_time.elapsed().as_nanos() as u64,0,0,0]});
    };
    let mut ready=pre.clone();
    let after_setup=guarded(None,||sts2_core::combat_loop::engine_resume_draw(&mut ready,0,*side));
    let setup_ns=prepare_time.elapsed().as_nanos() as u64;

    let screen_clock=Instant::now();
    // Fixed draw opportunities at the native pre-draw hook; hidden order is an unordered pool.
    let p=&pre.player;
    let mut remaining=(*n as usize).min(sts2_core::cards::HAND_LIMIT.saturating_sub(p.hand.len()));
    let top:Vec<_>=p.pinned_top.iter().filter(|u|p.draw.contains(u)).copied().collect();
    let bottom:Vec<_>=p.pinned_bottom.iter().filter(|u|p.draw.contains(u)).copied().collect();
    let pinned=remaining.min(top.len());
    remaining-=pinned;
    let middle=p.draw.len().saturating_sub(top.len()+bottom.len());
    let middle_draw=remaining.min(middle);
    remaining-=middle_draw;
    let bottom_draw=remaining.min(bottom.len());
    remaining-=bottom_draw;
    let discard=p.discard.len();
    let discard_draw=remaining.min(discard);
    let mut groups:BTreeMap<CardFact,Group>=BTreeMap::new();
    let mut add=|uid:CardUid,zone:u8| {
        let card=public::card(pre,uid);
        let group=groups.entry(card).or_insert(Group {uid,source:zone,retained:0,top:0,bottom:0,mid:0,discard:0});
        group.observe(uid,zone);
    };
    for &u in &p.hand { add(u,0); }
    for &u in top.iter().take(pinned) { add(u,1); }
    for &u in bottom.iter().take(bottom_draw) { add(u,2); }
    if middle_draw>0 {
        for &u in &p.draw { if !top.contains(&u)&&!bottom.contains(&u) { add(u,3); } }
    }
    if discard_draw>0 { for &u in &p.discard { add(u,4); } }
    let rows:Vec<_>=groups.into_iter().map(|(card,g)| {
        let odds=if g.retained+g.top+g.bottom>0 {1.} else {1.-miss(middle,g.mid,middle_draw)*miss(discard,g.discard,discard_draw)};
        (card,g,odds)
    }).collect();
    let mut by_prob:Vec<_>=(0..rows.len()).collect();
    let impact=|i:usize| {
        let c=&rows[i].0;
        c.damage.max(0).max(c.block.max(0))*c.replay.max(1).min(4) + 3*i32::from(c.card_type=="Power")
            + (c.variables.len()+c.enchantments.len()) as i32
    };
    by_prob.sort_by(|&a,&b|rows[b].2.total_cmp(&rows[a].2).then(impact(b).cmp(&impact(a))).then(a.cmp(&b)));
    let mut by_impact=by_prob.clone();
    by_impact.sort_by(|&a,&b|impact(b).cmp(&impact(a)).then(rows[b].2.total_cmp(&rows[a].2)).then(a.cmp(&b)));
    let mut selected=Vec::new();
    if let Some(&known)=by_prob.iter().find(|&&i|rows[i].1.top+rows[i].1.retained+rows[i].1.bottom>0) { selected.push(known); }
    for picks in [&by_prob,&by_impact,&by_prob,&by_impact] {
        if selected.len()>=TYPES {break;}
        if let Some(&idx)=picks.iter().find(|j|!selected.contains(j)) {selected.push(idx);}
    }
    let screen_ns=screen_clock.elapsed().as_nanos() as u64;
    let setup_missing=match after_setup {
        Ok(StepResult::Advanced) if ready.pending_choice.is_none() && !ready.is_over=>None,
        Ok(StepResult::PendingChoice)=>Some("start_tail_choice"),
        Ok(_)=>Some("start_tail_ended"),
        Err(ref e)=>Some(reason(&**e)),
    };
    let snapshot_clock=Instant::now();
    let ready_board=setup_missing.is_none().then(||public::board(&ready));
    let setup=ready_board.as_ref().map(|b| {
        let origins:Vec<_>=ready.enemy_uids.iter().map(|id|boundary.enemy_uids.iter().position(|before|before==id)).collect();
        json!({"player":[b.hp,b.block,b.energy,i32::from(b.stars),b.max_hp],
               "powers":b.powers,"enemies":b.enemies,"enemy_origins":origins,"hand":b.hand.len()})
    });
    let mut encode_ns=snapshot_clock.elapsed().as_nanos() as u64;
    let mut plans=Vec::new();
    let mut entries=Vec::new();
    for idx in selected {
        let (card,g,p)=&rows[idx];
        let mut entry=json!({"card":card,"prob":p,"retained":g.retained,"top":g.top,"bottom":g.bottom,"middle":g.mid,
            "discard":g.discard,"source":g.source,"cost":null,"legal":null,"status":"setup_missing","actions":[]});
        if setup_missing.is_none() {
            let mut conditional=ready.clone();
            let player=&mut conditional.player;
            if !player.hand.contains(&g.uid) {
                let available=player.draw.contains(&g.uid)||player.discard.contains(&g.uid);
                if !available || player.hand.len()>=sts2_core::cards::HAND_LIMIT {
                    entry["status"]=json!("conditional_card_unavailable");entries.push(entry);continue;
                }
                player.draw.retain(|u| *u!=g.uid);
                player.discard.retain(|u| *u!=g.uid);
                player.pinned_top.retain(|u| *u!=g.uid);
                player.pinned_bottom.retain(|u| *u!=g.uid);
                player.hand.push(g.uid);
            }
            let pos=player.hand.iter().position(|&u|u==g.uid).unwrap();
            entry["cost"]=json!(public::card(&conditional,g.uid).cost);
            let acts:Vec<_>=sts2_core::legal_actions(&conditional).into_iter().filter(|a|matches!(a,Action::PlayCard {hand_index,..} if *hand_index as usize==pos)).collect();
            entry["legal"]=json!(acts.len());
            entry["status"]=json!(if acts.is_empty(){"unplayable"}else{"available"});
            if !acts.is_empty() {
                let started=Instant::now();
                let inserted=public::board(&conditional);
                encode_ns+=started.elapsed().as_nanos() as u64;
                plans.push((entries.len(),conditional,inserted,acts));
            }
        }
        entries.push(entry);
    }
    let mut attempts=0;
    let mut play_ns=0u64;
    for rank in 0..TARGETS {
        for (idx,conditional,inserted,acts) in &plans {
            if attempts>=TARGETS {break;}
            let Some(act)=acts.get(rank) else {continue;};
            attempts+=1;
            let target=match act { Action::PlayCard{target,..}=>*target,_=>unreachable!() };
            let clock=Instant::now();
            let mut trial=conditional.clone();
            let outcome=guarded(None,||sts2_core::apply(&mut trial,act.clone()));
            play_ns+=clock.elapsed().as_nanos() as u64;
            let started=Instant::now();
            let (result,missing)=match outcome {
                Ok(StepResult::Advanced|StepResult::CombatWon|StepResult::CombatLost) if trial.pending_choice.is_none()=> {
                    let delta=effect(&ready,ready_board.as_ref().unwrap(),inserted,&trial);
                    let missing=if delta.is_some(){None}else{Some("enemy_alignment_missing")};
                    (delta,missing)
                },
                Ok(StepResult::PendingChoice)=> (None,Some("card_choice")),
                Ok(_)=> (None,Some("card_incomplete")),
                Err(ref e)=> (None,Some(reason(&**e))),
            };
            encode_ns+=started.elapsed().as_nanos() as u64;
            entries[*idx]["actions"].as_array_mut().unwrap().push(json!({"target":target,"effect":result,"missing":missing}));
        }
    }
    json!({"approx":true,"probability":"base_draw_uniform_pools","omitted":"other_draws_and_draw_triggers",
        "draw":n,"bag":[middle,middle_draw],"shuffle":[discard,discard_draw],"guaranteed_top":pinned,
        "guaranteed_bottom":bottom_draw,"retained":p.hand.len(),"available_types":rows.len(),"missing":setup_missing,
        "setup":setup,"groups":entries,"attempts":attempts,"transitions":2+attempts,
        "times":[setup_ns,screen_ns,play_ns,encode_ns]})
}

fn strip_timing(packet:&mut Value) {
    packet.as_object_mut().unwrap().remove("times");
}

fn perturb(state:&CombatState) -> CombatState {
    let mut s=state.clone();
    let p=&mut s.player;
    let slots:Vec<_>=p.draw.iter().enumerate().filter_map(|(i,u)|
        (!p.pinned_top.contains(u)&&!p.pinned_bottom.contains(u)).then_some(i)).collect();
    for i in 0..slots.len()/2 {p.draw.swap(slots[i],slots[slots.len()-1-i]);}
    s.run_rng=sts2_core::run_rng_set::RunRngSet::new_for(s.game_version,7654309);
    s
}

fn replay_tap(state:&CombatState,marker:i32,_:bool) {
    if marker>=0 { DRAW_ROWS.with(|rows|rows.borrow_mut().push(marker)); }
    if marker!=-12 {return;}
    let packet=probe_packet(state);
    if PERTURB.with(|flag|flag.get()) {
        let mut a=packet.clone();
        let mut b=probe_packet(&perturb(state));
        strip_timing(&mut a);strip_timing(&mut b);
        assert_eq!(a,b,"future packet depends on hidden order or RNG");
    }
    let board=public::boundary_board(state);
    // Earlier archives serialized stale pin slots. Only the raw native projection is used
    // to verify such a discrepancy; the model always receives the current live-pin board.
    let mut legacy=serde_json::Map::new();
    if board.top.len()!=state.player.pinned_top.len() {
        legacy.insert("top".into(),json!(state.player.pinned_top.iter().map(|&u|public::card(state,u)).collect::<Vec<_>>()));
    }
    if board.bottom.len()!=state.player.pinned_bottom.len() {
        legacy.insert("bottom".into(),json!(state.player.pinned_bottom.iter().map(|&u|public::card(state,u)).collect::<Vec<_>>()));
    }
    TAPE_ROWS.with(|rows|rows.borrow_mut().push(json!([board,packet,legacy])));
}

pub(super) fn replay(work:&Path,jobs:&Value) {
    let mut output=Vec::new();
    for job in jobs.as_array().unwrap() {
        let seed=job["seed"].as_u64().unwrap() as u32;
        let tape=job["physical"].as_array().unwrap();
        let mut d=Driver::new(seed);
        let mut frame=d.observe();
        let mut rows=Vec::new();
        let mut draws=Vec::new();
        let mut settled=Vec::new();
        let mut decks=Vec::new();
        let mut last_combat=false;
        PERTURB.with(|flag|flag.set(job["perturb_packets"]==true));
        for (step,action) in tape.iter().enumerate() {
            let native=action.as_u64().unwrap() as usize;
            let view=frame.view();
            let combat=view.combat.is_some();
            let encounter=d.environment().encounter();
            if combat && !last_combat {decks.push(json!([step,view.run.deck]));}
            let local=(0..view.menu.len()).find(|&i|frame.native_index(i)==Some(native)).expect("future tape legality");
            if combat {sts2_core::combat_loop::REP9B_PRE_DRAW.with(|v|v.set(Some(replay_tap)));}
            let next=d.step(&frame,local).expect("future tape execution");
            sts2_core::combat_loop::REP9B_PRE_DRAW.with(|v|v.set(None));
            TAPE_ROWS.with(|v|rows.extend(v.borrow_mut().drain(..).map(|r|json!([step,r]))));
            DRAW_ROWS.with(|v|draws.extend(v.borrow_mut().drain(..).map(|n|json!([step,n]))));
            let ended=combat && (next.view().combat.is_none()||d.environment().encounter()!=encounter||d.environment().outcome().is_some());
            if ended {
                let death=d.environment().outcome()==Some(Outcome::Death);
                settled.push(json!([step,if death{0}else{hp(next.view())},!death]));
            }
            last_combat=combat&&!ended;
            frame=next;
        }
        output.push(json!({"world":seed,"actions":tape.len(),"cs":rows,"settled":settled,"draws":draws,"decks":decks}));
    }
    fs::write(work.join("episodes.json"),serde_json::to_vec(&output).unwrap()).unwrap();
}
