// Injected in the research copy of outer_build. The historical driver supplies
// offers only. Never copy its later deck, RNG, reward effects or room to fixed.
fn rp6_draft(mut driver:Driver, mut frame:Frame, q:&Value)
    -> Result<(Driver,Frame,Value), &'static str> {
    if q["rp6"].is_null() {return Ok((driver,frame,Value::Null));}
    let spec=&q["rp6"];
    if !spec.is_object() || spec["domain"]!="fixed-glory-1" || q["rp5_single"]!=true ||
        q["rp5_no_manual"]!=true || q["hp"]!="full" || q["tp8_natural"]==true {
        return Err("rp6_domain");
    }
    let items=spec["items"].as_array().ok_or("rp6_items")?;
    if items.is_empty() || items.len()>20 {return Err("rp6_size");}
    let mut fixed=driver.environment().clone();
    let base=inventory(&fixed,&frame);
    let mut audit=Vec::new();
    let mut step=q["prefix"].as_array().ok_or("rp6_prefix")?.len();
    for (j,it) in items.iter().enumerate() {
        let gap=it["gap"].as_array().ok_or("rp6_gap")?;
        if (j==0)!=gap.is_empty() {return Err("rp6_order");}
        if j>0 {(driver,frame)=replay(driver,gap)?;}
        step+=gap.len();
        let history=driver.environment();
        let rm=&history.rm;
        let options=rm.card_reward_options();
        let n=options.len();
        let v=frame.view();
        if it["step"]!=step || v.run.act!=3 || v.run.phase!="CardReward" ||
            rm.card_offer_choose_screen() || rm.card_reward_bundles().is_some() ||
            rm.run_state.event_combat.is_some() || n==0 || v.menu.len()!=n+1 ||
            history.card_projection(v.menu,true).is_none() {
            return Err("rp6_menu");
        }
        let idx=it["pick"].as_u64().ok_or("rp6_pick")? as usize;
        if idx>n {return Err("rp6_out_of_range");}
        if fixed.rm.run_state.owns_active_relic(sts2_core::RelicId::BookOfFiveRings) {
            return Err("rp6_listener");
        }
        let verify=spec["adjacent"]==true;
        let mut checked=Vec::new();
        let before=fixed.rm.run_state.master_deck.len();
        let mut selected=None;
        for i in 0..=n {
            let expected=if i==n {None} else {Some(i)};
            if frame.native_index(i)!=Some(i) ||
                format!("{:?}",v.menu[i])!=format!("PickCardReward {{ idx: {expected:?} }}") {
                return Err("rp6_legal");
            }
            let offer=if i<n {
                let up=rm.card_reward_upgraded_flags().get(i)==Some(&true);
                let mut card=sts2_core::build_card_for_version(options[i],up,rm.run_state.game_version)
                    .ok_or("rp6_factory")?;
                if let Some(ench)=rm.card_reward_enchantments().get(i) {
                    if !ench.is_empty() {card.enchantments=*ench;}
                }
                Some(card)
            }else{None};
            let take=|s:&mut sts2_core::runstate::RunState| {
                if let Some(card)=offer.clone() {
                    s.add_card_to_deck_with_hooks(card,sts2_core::relic_effects::AddSource::Reward);
                }
            };
            if verify {
                // An actual pick at this *historical* menu, compared with the
                // isolated add at exactly that point, on all options incl skip.
                let mut branch=driver.clone();
                let next=branch.step(&frame,i).map_err(|_|"rp6_native_pick")?;
                let mut control=history.clone();
                take(&mut control.rm.run_state);
                if control.rm.run_state.master_deck!=branch.environment().rm.run_state.master_deck {
                    return Err("rp6_native_deck");
                }
                let mut probe=Driver::from_environment(control);
                let pose=probe.observe();
                let a=inventory(probe.environment(),&pose);
                let b=inventory(branch.environment(),&next);
                for k in ["deck","instances","relics","native_counters","gold","hp","max","potions","potion_slots","belt"] {
                    if a[k]!=b[k] {return Err("rp6_native_effect");}
                }
                let mut local=fixed.clone();
                take(&mut local.rm.run_state);
                let mut temp=Driver::from_environment(local);
                let test=temp.observe();
                let state=inventory(temp.environment(),&test);
                for k in ["relics","native_counters","gold","hp","max","potions","potion_slots","belt"] {
                    if state[k]!=base[k] {return Err("rp6_resource_effect");}
                }
                let deck=state["deck"].as_array().ok_or("rp6_missing")?;
                if deck.len()!=before+usize::from(i<n) {return Err("rp6_extra");}
                let shown=offer.as_ref().map(|c|crate::public::CardFact::new(c,c.local_cost().into()));
                checked.push(json!({"display":shown,"stored":deck.get(before),"uid":state["instances"][before],
                   "historical_add":&b["deck"].as_array().unwrap()[v.run.deck.len()..],"adjacent":true}));
            }
            if i==idx {selected=offer.clone();}
        }
        if let Some(card)=selected {
            fixed.rm.run_state.add_card_to_deck_with_hooks(card,sts2_core::relic_effects::AddSource::Reward);
        }
        if fixed.rm.run_state.master_deck.len()!=before+usize::from(idx<n) {return Err("rp6_size_change");}
        audit.push(json!({"step":step,"pick":idx,"slot":if idx<n{Some(before)}else{None},"checks":checked}));
    }
    let mut restored=Driver::from_environment(fixed);
    let snap=restored.observe();
    let state=inventory(restored.environment(),&snap);
    for k in ["relics","native_counters","gold","hp","max","potions","potion_slots","belt","floor","boss","act"] {
        if state[k]!=base[k] {return Err("rp6_fixed_effect");}
    }
    Ok((restored,snap,json!({"domain":"fixed-glory-1","audit":audit,"base":base})))
}
