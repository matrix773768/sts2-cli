#[derive(Default)]
struct OpenMenu {
    choices: Vec<Value>,
    reference: bool,
    prefixes: Vec<Value>,
    attempts: usize,
    root_tried: usize,
    transitions: usize,
    chance: usize,
    unknown_draw: usize,
    budget: usize,
    invalid: usize,
    uncertain: usize,
    duplicates: usize,
    legal: usize,
    admitted: usize,
    terminal: usize,
    known_draws: usize,
}
impl OpenMenu {
    fn stats(&self) -> Value {
        json!({"attempts":self.attempts,"root_tried":self.root_tried,"unknown_draw":self.unknown_draw,"steps":self.transitions,"chance":self.chance,
        "budget_frontiers":self.budget,"invalid":self.invalid,"uncertain_kept":self.uncertain,
        "duplicates":self.duplicates,"legal":self.legal,"admitted":self.admitted,
        "terminal":self.terminal,"known_draws":self.known_draws,"has_reference":self.reference})
    }
}
struct Frontier {
    parent: std::rc::Rc<Driver>,
    path: Vec<usize>,
    next: usize,
    reference: bool,
    rank: usize,
}
fn all_ranked(v: View, prior: &[usize]) -> Vec<usize> {
    let mut ordered = prior.to_vec();
    for i in 0..v.menu.len() {
        if v.masked != Some(i) && !ordered.contains(&i) {
            ordered.push(i);
        }
    }
    ordered
}
fn open_scores(v: View, a: &Assets, f: &Features, r: &Rules, net: &Policy) -> Vec<usize> {
    let mut encoder = Encoder::default();
    let raw = encoder.encode(v, a);
    let mut filtered = raw.clone();
    filtered.actions.retain(|x| {
        let a = v.menu[x.native_menu_index as usize];
        !(hp(v) == maxhp(v)
            && blood(v, a)
            && v.combat.unwrap().powers.is_empty()
            && belt(v) < v.run.belt_capacity as usize
            && !v
                .combat
                .unwrap()
                .relics
                .iter()
                .any(|(k, _)| matches!(k.as_str(), "ReptileTrinket" | "BeltBuckle"))
            && raw.actions.iter().any(|c| {
                let y = v.menu[c.native_menu_index as usize];
                !blood(v, y) && !matches!(y, DiscardPotion { .. })
            }))
    });
    let local = battle_local::local(&filtered, v, true);
    let mut p = prepare(&local, a, f);
    battle_local::forecast(&local, &mut p, v);
    preview::add(&mut p, v);
    let g = net.graph(&local, &p, r);
    let pred = net.1.borrow_mut().run_phase(&p, &g, false, 1.5, false);
    all_ranked(v, &ranked_actions(&p, &pred.logits))
}
fn open_plan(
    root: &Driver,
    a: &Assets,
    f: &Features,
    r: &Rules,
    net: &Policy,
    prior: &[usize],
    salt: u64,
    limit: usize,
) -> OpenMenu {
    use std::{collections::VecDeque, rc::Rc};
    let mut out = OpenMenu::default();
    let mut shell = Driver::from_environment(root.environment().search_copy(salt));
    let frame = shell.observe();
    let ranked = all_ranked(frame.view(), prior);
    out.legal = frame.view().menu.len() - usize::from(frame.view().masked.is_some());
    out.admitted = ranked.len();
    let parent = Rc::new(shell);
    let mut queue = VecDeque::new();
    for (rank, &next) in ranked.iter().enumerate() {
        queue.push_back(Frontier {
            parent: parent.clone(),
            path: vec![],
            next,
            reference: rank == 0,
            rank,
        });
    }
    let mut exact: Vec<Option<sts2_core::CombatState>> = vec![];
    while out.transitions < limit && !queue.is_empty() {
        let node = queue.pop_front().unwrap();
        let mut branch = (*node.parent).clone();
        if node.path.is_empty() {
            out.root_tried += 1;
        }
        let mut actions = node.path;
        let mut next = node.next;
        let reference = node.reference;
        out.attempts += 1;
        let mut state = None;
        let mut end = None;
        loop {
            let before = branch.observe();
            let Some(local) =
                (0..before.view().menu.len()).find(|&i| before.native_index(i) == Some(next))
            else {
                out.invalid += 1;
                break;
            };
            actions.push(next);
            out.transitions += 1;
            sts2_core::combat_loop::REP9B_PRE_DRAW.with(|v| v.set(Some(planning_boundary)));
            sts2_core::REP12_OPEN.with(|v| v.set(true));
            sts2_core::REP12_SPECULATIVE.with(|v| v.set(true));
            let moved = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
                branch.step(&before, local)
            }));
            sts2_core::REP12_SPECULATIVE.with(|v| v.set(false));
            sts2_core::REP12_OPEN.with(|v| v.set(false));
            sts2_core::combat_loop::REP9B_PRE_DRAW.with(|v| v.set(None));
            out.known_draws += sts2_core::REP12_KNOWN.with(|v| v.replace(0));
            match moved {
                Err(e) => {
                    if let Some(hp) = e.downcast_ref::<sts2_core::OpenSettled>() {
                        end = Some(json!({"terminal":true,"hp":hp.0}));
                    } else {
                        match e.downcast_ref::<&str>() {
                            Some(&reason @ ("rep12-chance" | "rep12-draw")) => {
                                out.chance += 1;
                                if reason == "rep12-draw" {
                                    out.unknown_draw += 1;
                                }
                                out.prefixes.push(json!({"prefix":&actions[..actions.len()-1],"reveal_action":next,"reference":reference}));
                            }
                            Some(&"rep12-c") => {
                                let s = PLAN_C.with(|v| v.borrow_mut().take().unwrap());
                                end = Some(json!(spire_engine::public::board(&s)));
                                state = Some(s);
                            }
                            _ => {
                                out.invalid += 1;
                                out.prefixes.push(json!({"exception_path":actions}));
                            }
                        }
                    }
                    break;
                }
                Ok(Err(_)) => {
                    out.invalid += 1;
                    break;
                }
                Ok(Ok(after)) => {
                    if after.view().combat.is_none() || branch.environment().outcome().is_some() {
                        let death = branch.environment().outcome() == Some(Outcome::Death);
                        end = Some(json!({"terminal":true,"hp":if death{0}else{hp(after.view())}}));
                        break;
                    }
                    if out.transitions >= limit {
                        out.budget += 1;
                        break;
                    }
                    let order = open_scores(after.view(), a, f, r, net);
                    if order.is_empty() {
                        out.invalid += 1;
                        break;
                    }
                    let parent = Rc::new(branch.clone());
                    for &other in order.iter().skip(1) {
                        if queue.len() >= limit {
                            out.budget += 1;
                            continue;
                        }
                        queue.push_back(Frontier {
                            parent: parent.clone(),
                            path: actions.clone(),
                            next: other,
                            reference: false,
                            rank: node.rank,
                        });
                    }
                    next = order[0];
                }
            }
        }
        if let Some(value) = end {
            if reference {
                out.reference = true
            }
            let mut equivalent = false;
            let mut ambiguous = false;
            for (i, _) in out
                .choices
                .iter()
                .enumerate()
                .filter(|(_, v)| v["end"] == value)
            {
                if state.is_some() && exact[i] == state {
                    equivalent = true;
                    break;
                }
                ambiguous = true;
            }
            if equivalent {
                out.duplicates += 1;
                continue;
            }
            if ambiguous {
                out.uncertain += 1
            }
            if state.is_none() {
                out.terminal += 1
            }
            exact.push(state);
            out.choices.push(
                json!({"actions":actions,"end":value,"rank":node.rank,"reference":reference}),
            );
        }
    }
    out.budget += queue.len();
    out
}
