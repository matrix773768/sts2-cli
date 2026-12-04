use super::*;

#[derive(Clone)]
pub(super) struct StaticPlan {
    pub(super) members: BTreeSet<Card>,
    order: Vec<Card>,
    targets: BTreeMap<Card, Vec<Option<Enemy>>>,
}

impl StaticPlan {
    fn new(actor: &Actor, menu: &Menu, members: BTreeSet<Card>, h: &Hypothesis) -> Self {
        let mut order: Vec<_> = actor.hand.iter().copied().filter(|c| members.contains(c)).collect();
        order.sort_by(|&a,&b| actor.order_priority(b,&members).total_cmp(&actor.order_priority(a,&members)));
        // Target assignments are made once at the root, conditioning on the preceding assignments.
        let mut previous = Vec::new();
        let targets = order.iter().map(|&card| {
            let mut domain = menu.domains[&card].clone();
            domain.sort_by(|&a,&b| {
                let prior = |target| actor.target_score(card,target,&members,&previous);
                let forced = h.targets.get(&card);
                (forced == Some(&b)).cmp(&(forced == Some(&a)))
                    .then(prior(b).total_cmp(&prior(a))).then(actor.enemy_order(a,b))
            });
            if let Some(&target) = domain.first() { previous.push(Played {card,target}); }
            (card,domain)
        }).collect();
        Self {members,order,targets}
    }
}

#[derive(Clone)]
pub(super) struct Offer {
    pub(super) change: Change,
    pub(super) anchor: Prefix,
    pub(super) rank: f32,
    identity_guard: bool,
}

fn permitted(m: Move, node: &Prefix, h: &Hypothesis) -> bool {
    let Some(p) = m.played else { return true; };
    if h.usage(p.card) == Some(false) { return false; }
    if node.played.iter().any(|q| q.card == p.card) { return true; }
    if h.targets.get(&p.card).is_some_and(|&e| e != p.target) { return false; }
    !h.before.iter().any(|&(a,b)| b==p.card && !node.played.iter().any(|q| q.card==a))
}

fn rank_targets(actor: &Actor, moves: &mut [Move], card: Card, full: &BTreeSet<Card>, node: &Prefix) {
    moves.sort_by(|a,b| {
        let target = |m:&Move| m.played.unwrap().target;
        let score = |m:&Move| actor.target_score(card,target(m),full,&node.played);
        score(b).total_cmp(&score(a)).then(actor.enemy_order(target(a),target(b))).then(a.index.cmp(&b.index))
    });
}

pub(super) fn pick(actor: &Actor, menu: &Menu, node: &Prefix, h: &Hypothesis, members: &BTreeSet<Card>,
                   static_plan: Option<&StaticPlan>, released: &mut BTreeSet<(Card,Card)>, counts: &mut Counts,
                   prior: &[usize]) -> Option<Move> {
    if let Some(index) = h.forced_native(&node.actions) {
        return menu.find(index).filter(|&m| permitted(m,node,h));
    }
    let native_fallback = || prior.iter().find_map(|&index| menu.find(index).filter(|&m| permitted(m,node,h)));
    if menu.pending { return native_fallback(); }
    let mut chosen: BTreeMap<Card,Vec<Move>> = BTreeMap::new();
    for &m in &menu.moves {
        if let Some(play) = m.played {
            if members.contains(&play.card) && permitted(m,node,h) { chosen.entry(play.card).or_default().push(m); }
        }
    }
    if chosen.is_empty() {
        if static_plan.is_none() && !members.is_empty() { tick(counts,"locally_blocked",1); }
        return menu.end.and_then(|a| menu.find(a)).or_else(native_fallback);
    }
    // Hard orders restrict the legal moves above. Only these learned soft edges may be released.
    let mut soft = Vec::new();
    for &b in chosen.keys() {
        for &a in members {
            let weight = actor.margin(a,b);
            let key = pair(a,b);
            if a != b && weight >= 0.7 && !released.contains(&key) && !h.open_order.contains(&key) && !h.before.contains(&(b,a)) {
                soft.push((a,b,weight));
            }
        }
    }
    let mut priority = if let Some(plan) = static_plan { plan.order.clone() } else {
        let mut cards: Vec<_> = chosen.keys().copied().collect();
        cards.sort_by(|&a,&b| actor.order_priority(b,members).total_cmp(&actor.order_priority(a,members)));
        cards
    };
    priority.retain(|c| chosen.contains_key(c));
    let card = loop {
        if let Some(&card) = priority.iter().find(|&&c| !soft.iter().any(|&(_,b,_)| b == c)) { break card; }
        let (idx, &(a,b,_)) = soft.iter().enumerate().min_by(|a,b| a.1.2.total_cmp(&b.1.2))?;
        released.insert(pair(a,b));
        soft.remove(idx);
        tick(counts,"soft_order_released",1);
    };
    let mut ready = chosen.remove(&card).unwrap();
    if let Some(plan) = static_plan {
        let order = &plan.targets[&card];
        ready.sort_by_key(|m| order.iter().position(|&x| x == m.played.unwrap().target).unwrap_or(usize::MAX));
    } else {
        let full = members.iter().copied().chain(node.played.iter().map(|p| p.card)).collect();
        rank_targets(actor,&mut ready,card,&full,node);
        tick(counts,"delayed_target",usize::from(ready.len()>1 && !h.targets.contains_key(&card)));
        tick(counts,"delayed_order",usize::from(priority.len()>1));
    }
    ready.first().copied()
}

pub(super) fn offers(actor: &Actor, menu: &Menu, node: &Prefix, root: &Prefix, first_seen: &BTreeMap<Card,Prefix>,
                     h: &Hypothesis, members: &BTreeSet<Card>, margins: &BTreeMap<Card,f32>, selected: Option<Move>) -> Vec<Offer> {
    let mut proposals = Vec::new();
    let mut offer = |change, anchor: &Prefix, rank| {
        let identity_guard = match &change {
            Change::Use(card,_) => !actor.known(*card),
            Change::Swap(a,b)|Change::Before(a,b)|Change::Unlock(a,b) => !actor.known(*a)||!actor.known(*b),
            Change::Target(card,enemy) => !actor.known(*card)||enemy.is_some_and(|e|!actor.known_enemy(e)),
            Change::Native(..) => false,
        };
        proposals.push(Offer {change,anchor:anchor.clone(),rank,identity_guard});
    };
    let anchor = |card| if actor.known(card) { root } else { first_seen.get(&card).unwrap_or(node) };
    let joined_at = |a,b| if anchor(a).actions.len() >= anchor(b).actions.len() { anchor(a) } else { anchor(b) };
    for (&card,&margin) in margins {
        if h.usage(card).is_none() {
            // The constraint can change earlier completion choices. Rewind before the instance could influence them.
            offer(Change::Use(card,!members.contains(&card)),anchor(card),margin.abs());
        }
    }
    // Within the use dimension, keep a slot for a currently legal low-prior card.
    // These offers retain the same global physical and logical ceilings.
    if let Some((&card,_)) = margins.iter().filter(|(c,score)| **score<0.0 && !members.contains(c) && menu.ready.contains(c)
          && h.usage(**c).is_none()).min_by(|a,b|a.1.total_cmp(b.1)) {
        offer(Change::Use(card,true),anchor(card),-1.0);
    }
    let weakest = members.iter().filter(|&&c| h.usage(c).is_none()).min_by(|a,b| margins[a].total_cmp(&margins[b]));
    let next = margins.iter().filter(|(c,_)| !members.contains(c) && menu.ready.contains(c) && h.usage(**c).is_none())
        .max_by(|a,b| a.1.total_cmp(b.1));
    if let (Some(&drop),Some((&add,&value))) = (weakest,next) {
        offer(Change::Swap(drop,add),joined_at(drop,add),margins[&drop].abs()+value.abs());
    }

    if let Some(play) = selected.and_then(|a| a.played) {
        if !h.targets.contains_key(&play.card) && !node.played.iter().any(|a| a.card==play.card) {
            let full = members.iter().copied().chain(node.played.iter().map(|p| p.card)).collect();
            let score = |target| actor.target_score(play.card,target,&full,&node.played);
            for alternate in menu.moves.iter().filter_map(|m| m.played).filter(|p| p.card==play.card && p.target!=play.target) {
                offer(Change::Target(play.card,alternate.target),node,(score(play.target)-score(alternate.target)).abs());
            }
        }
        for &other in members {
            if other == play.card || h.before.contains(&(play.card,other)) || h.before.contains(&(other,play.card)) { continue; }
            let margin = actor.margin(play.card,other).abs();
            if margin >= 0.7 && !h.open_order.contains(&pair(play.card,other)) {
                offer(Change::Unlock(play.card,other),joined_at(play.card,other),margin);
            }
            offer(Change::Before(other,play.card),joined_at(play.card,other),margin);
        }
    }

    if h.forced_native(&node.actions).is_none() {
        let mut available = menu.aux.clone();
        if let Some(index) = menu.end { available.push(index); }
        available.extend(menu.moves.iter().filter(|m| m.played.is_some_and(|p| node.played.iter().any(|used| used.card==p.card)))
                         .map(|m| m.index));
        for index in available {
            if selected.is_none_or(|m| m.index!=index) {
                offer(Change::Native(node.actions.clone(),index),node,0.0);
            }
        }
    }
    proposals
}

fn write_generated(search: &mut Search, trial: &Trial) {
    tick(&mut search.counts,"hypotheses_generated",1);
    if search.detailed {
        let members = trial.plan.as_ref().map(|p| &p.members);
        let assignments = trial.plan.as_ref().map(|p| &p.targets);
        search.generated.push(json!({"trial":trial.id,"parent":trial.parent,"dimension":trial.dimension,
            "anchor":trial.anchor.actions,"identity_origin":trial.hypothesis.identity_origin(),"changes":trial.changes,
            "static_members":members,"static_targets":assignments}));
    }
}

pub(super) fn static_menu(search: &mut Search, menu: &Menu, mut sets: Vec<BTreeSet<Card>>) -> Vec<Trial> {
    for &card in &search.actor.hand { sets.push(BTreeSet::from([card])); }
    sets.push(BTreeSet::new());
    let mut seen = BTreeSet::new();
    sets.retain(|set| seen.insert(set.clone()));
    // Generate every retained use set's own target/order lists at the root. Round robin between
    // use sets within those lists keeps the leading set from monopolizing the shared queue.
    let mut normal = VecDeque::new();
    let mut target_sets = Vec::new();
    let mut order_sets = Vec::new();
    for members in sets {
        let h = Hypothesis::default();
        let plan = StaticPlan::new(&search.actor,menu,members.clone(),&h);
        normal.push_back((members.clone(),None,"use"));
        let mut target = Vec::new();
        let mut order = Vec::new();
        for (&card, choices) in &plan.targets {
            for &enemy in choices.iter().skip(1) {
                let score = |e| search.actor.target_score(card,e,&members,&[]);
                target.push(((score(choices[0])-score(enemy)).abs(),Change::Target(card,enemy)));
            }
        }
        for (i,&a) in plan.order.iter().enumerate() {
            for &b in &plan.order[i+1..] {
                let weight = search.actor.margin(a,b);
                let (earlier,later) = if weight>=0.7 {(a,b)} else if weight<=-0.7 {(b,a)} else {(a,b)};
                order.push((weight.abs(),Change::Before(later,earlier)));
                if weight.abs()>=0.7 { order.push((weight.abs(),Change::Unlock(earlier,later))); }
            }
        }
        for list in [&mut target,&mut order] { list.sort_by(|a,b|a.0.total_cmp(&b.0)); }
        target_sets.push((members.clone(), VecDeque::from(target)));
        order_sets.push((members, VecDeque::from(order)));
    }
    let mut target = VecDeque::new();
    let mut order = VecDeque::new();
    for (source, dest, tag) in [(&mut target_sets,&mut target,"target"),(&mut order_sets,&mut order,"order")] {
        let mut any = true;
        while any && dest.len()<search.limit.generated {
            any = false;
            for (set,list) in source.iter_mut() {
                if let Some((_,change))=list.pop_front() { dest.push_back((set.clone(),Some(change),tag));any=true; }
                if dest.len()>=search.limit.generated { break; }
            }
        }
    }
    let core = search.core.clone();
    let aux = menu.aux.iter().map(|&index|(core.clone(),Some(Change::Native(Vec::new(),index)),"aux")).collect();
    let mut queues: [VecDeque<_>;4] = [normal,target,order,aux];
    let mut plans = Vec::new();
    while plans.len() < search.limit.generated {
        let mut progressed = false;
        for queue in &mut queues {
            if plans.len() == search.limit.generated { break; }
            let Some((members,change,dimension)) = queue.pop_front() else { continue; };
            progressed = true;
            let changes = change.into_iter().collect::<Vec<_>>();
            let mut hypothesis = Hypothesis::default();
            if let Some(change)=changes.first() { hypothesis = hypothesis.with(change).unwrap(); }
            let plan = StaticPlan::new(&search.actor,menu,members,&hypothesis);
            let trial = Trial {id:plans.len()+1,parent:None,changes,hypothesis,anchor:search.root.clone(),plan:Some(plan),dimension};
            write_generated(search,&trial);
            plans.push(trial);
        }
        if !progressed { break; }
    }
    plans
}

fn enqueue(search: &mut Search, parent: &Trial, choices: Vec<Offer>, queues: &mut [VecDeque<Trial>;4],
           visited: &mut BTreeSet<(Vec<usize>,Hypothesis)>, ids: &mut usize) {
    for Offer {change,anchor,rank,identity_guard} in choices {
        if *ids>search.limit.generated { tick(&mut search.counts,"generation_limit_hits",1);break; }
        let mut h = match parent.hypothesis.with(&change) {
            Ok(h) => h,
            Err(code) => { tick(&mut search.counts,code,1);continue; }
        };
        if identity_guard {
            if let Err(code) = h.guard_identity(&anchor.actions) {
                tick(&mut search.counts,code,1);
                continue;
            }
            tick(&mut search.counts,"identity_guards",1);
        }
        if let Err(code) = h.valid(&anchor.played,&anchor.actions,false) {
            tick(&mut search.counts,code,1);
            continue;
        }
        if !visited.insert((anchor.actions.clone(),h.clone())) {
            tick(&mut search.counts,"duplicate_hypothesis",1);
            continue;
        }
        let dimension = change.dimension();
        if dimension==0 && rank<0.0 {tick(&mut search.counts,"low_prior_proposals",1);}
        let mut changes = parent.changes.clone();
        changes.push(change);
        let next = Trial { id:*ids, parent:Some(parent.id), changes, hypothesis:h, anchor,plan:None,dimension:DIMENSIONS[dimension] };
        *ids += 1;
        write_generated(search,&next);
        queues[dimension].push_back(next);
    }
}

pub(super) fn recursive(search: &mut Search, runner: &Walker) {
    let root = Trial { id:1,parent:None,changes:vec![],hypothesis:Hypothesis::default(),anchor:search.root.clone(),plan:None,dimension:"core" };
    write_generated(search,&root);
    let initial = search.execute(&root,runner,true);
    let mut queues: [VecDeque<Trial>;4] = std::array::from_fn(|_| VecDeque::new());
    let mut visited = BTreeSet::from([(Vec::new(),Hypothesis::default())]);
    let mut ids = 2;
    enqueue(search,&root,initial.proposals,&mut queues,&mut visited,&mut ids);
    let mut round = 0;
    while search.counts["hypotheses_attempted"] < search.limit.attempted && search.counts["logic_nodes"] < search.limit.logical {
        // Interleave dimensions. Every second pass gives descendants priority within the elected queue.
        // Neither priorities nor quotas depend on C values.
        let Some(bucket) = (0..4).map(|offset|(round+offset)%4).find(|&b| !queues[b].is_empty()) else { break; };
        let deep = (round/4)%2==1 || search.counts.get("recursive_attempts").copied().unwrap_or_default()==0;
        let pos = if deep { queues[bucket].iter().position(|h| h.changes.len()>=2).unwrap_or(0) } else {0};
        let trial = queues[bucket].remove(pos).unwrap();
        let walked = search.execute(&trial,runner,true);
        enqueue(search,&trial,walked.proposals,&mut queues,&mut visited,&mut ids);
        round += (bucket+4-round%4)%4+1;
    }
    tick(&mut search.counts,"queue_not_attempted",queues.iter().map(VecDeque::len).sum());
}
