    if job["search"] == true && combat && queued.is_empty() {
        let b = v.combat.unwrap();
        let open = job["open"] == true;
        let ranked = ranked_actions(&p, &pred.logits);
        let t = Instant::now();
        let salt = job["salt"].as_u64().unwrap_or(129);
        let legal = v.menu.len() - usize::from(v.masked.is_some());
        let mut log =
            json!({"step":steps,"turn":b.round,"legal":legal,"deck_size":v.run.deck.len()});
        let (choices, reference) = if open {
            let out = open_plan(&d, a, f, r, net, &ranked, salt, 32);
            log["stats"] = out.stats();
            log["prefixes"] = json!(out.prefixes);
            (out.choices, out.reference)
        } else if b.potions.is_empty() && b.choice.is_none() && !b.hand.is_empty() {
            LEGACY.with(|c| *c.borrow_mut() = [0; 4]);
            let choices = plan(&d, a, f, r, net, &ranked, salt);
            let counts = SEARCH_COST.with(|c| *c.borrow());
            let more = LEGACY.with(|c| *c.borrow());
            log["stats"] = json!({"legal":legal,"admitted":v.menu.iter().enumerate().filter(|(i,z)|Some(*i)!=v.masked && simple(b,**z)).count(),"steps":counts[1],"attempts":counts[0],"chance":counts[2],"ambiguous_drop":counts[3],"duplicates":counts[4],"unlisted":more[0],"belief_change":more[1],"budget_frontiers":more[2],"invalid":more[3]});
            let reference = !choices.is_empty();
            (choices, reference)
        } else {
            log["stats"] = json!({"legal":legal,"admitted":0,"steps":0,"legacy_root_gate":1});
            (vec![], false)
        };
        log["generation_ns"] = json!(t.elapsed().as_nanos() as u64);
        log["count"] = json!(choices.len());
        log["has_reference"] = json!(reference);
        if choices.len() >= 2 {
            println!(
                "{}",
                json!({"c_menu":choices,"deck":v.run.deck,"score_only":!reference})
            );
            std::io::stdout().flush().unwrap();
            let mut line = String::new();
            std::io::stdin().read_line(&mut line).unwrap();
            let chosen: usize = line.trim().parse().unwrap();
            if reference {
                queued = choices[chosen]["actions"]
                    .as_array()
                    .unwrap()
                    .iter()
                    .map(|x| x.as_u64().unwrap() as usize)
                    .collect();
                expected = choices[chosen]["end"].clone();
                log["chosen"] = json!(chosen);
            } else {
                log["score_only"] = json!(chosen);
            }
        }
        log["options"] = json!(choices);
        menu_log.push(log);
    }
    if let Some(next) = queued.pop_front() {
        native = next;
    }
    if job["open"] == true {
        if let Some(force) = job["force"].get(steps).and_then(|v| v.as_u64()) {
            native = force as usize;
        }
    }
    let idx = p
        .actions
        .iter()
        .position(|a| a[2] as usize == native)
        .unwrap_or_else(|| {
            assert!(job["eval"] == true && job["open"] == true);
            idx
        });
