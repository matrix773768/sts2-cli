        let baseline=p.actions[idx][2] as usize;
        let record=!combat && fork.is_none() && job["record"]==true;
        let projections=if !combat && v.run.phase=="CardReward"{d.environment().card_projection(v.menu,job["extended"]==true)}else{None};
        if projections.is_none() && v.menu.iter().any(|m|matches!(m,PickCardReward{..})){unsupported+=1;}
        let mut native=baseline;
        let mut opts=Value::Null;
        if let Some(ref adds)=projections.as_ref().filter(|_|matches!(v.menu[baseline],PickCardReward{..})) {
            assert!(v.masked.is_none() && adds.len()==v.menu.len());
            let mut pre=ledger.state(v,d.environment().visible_boss());
            pre["phase"]=json!("AfterCardChoice");pre["moves"]=json!([]);
            let candidates:Vec<_>=adds.iter().map(|(cards,gold)|{
                let mut post=pre.clone();
                for card in cards {post["deck"].as_array_mut().unwrap().push(json!(ledger.card(card)));}
                post["gold"]=json!(v.run.gold+gold);
                post
            }).collect();
            let scope=fork.is_none() && !rooted && job["root_floor"].as_i64().is_some_and(|f|v.run.floor as i64>=f);
            if scope {
                for i in 0..adds.len(){
                    pending.push((d.clone(),steps,i,json!({"base":baseline})));
                }
                rooted=true;
            }
            if let Some((_,_,i,_))=&fork {if steps==0 {native=*i;}}
            if job["infer"]==true {
                let clock=Instant::now();
                let physical:Vec<_>=(0..adds.len()).filter(|i|matches!(v.menu[*i],PickCardReward{..})).collect();
                let eligible:Vec<_>=physical.iter().map(|i|&candidates[*i]).collect();
                println!("{}",json!({"states":eligible,"cards":ledger.cards,"maps":ledger.maps}));
                std::io::stdout().flush().unwrap();
                let mut line=String::new();std::io::stdin().read_line(&mut line).unwrap();
                native=physical[line.trim().parse::<usize>().unwrap()];
                inference_ns+=clock.elapsed().as_nanos() as u64;
            }
            picks.push(json!([steps,baseline,native,matches!(v.menu[native],PickCardReward{idx:None})]));
            if record {opts=json!(candidates);}
        }
        if let PickCardReward{idx:choice}=v.menu[native]{all_card_picks.push(json!([steps,baseline,native,choice.is_none()]));}
        let idx=p.actions.iter().position(|a|a[2] as usize==native).unwrap();
        if record {
            let r=v.run;
            detailed.push(json!({"step":steps,"pre":ledger.state(v,d.environment().visible_boss()),
                "opts":opts,"base":baseline,"action":native,"mask":v.masked,"menu":v.menu.iter().map(|a|format!("{a:?}")).collect::<Vec<_>>(),
                "offers":{"cards":r.card_reward,"bundles":r.card_reward_bundles,"enchant":r.card_reward_enchants,
                "rewards":r.rewards,"event":r.event,"options":r.options,"rest":r.rest_options,"shop":r.shop,
                "grant":v.offers.grant,"chest":v.offers.chest,"relic":v.offers.relic,"swap":v.offers.swap,"boss_relics":r.boss_relics}}));
        }
