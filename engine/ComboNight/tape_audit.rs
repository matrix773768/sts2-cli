fn audit_worlds(jobs:&Value,work:&Path){
    let mut result=Vec::new();
    for job in jobs.as_array().unwrap() {
        let mut driver=Driver::new(job["seed"].as_u64().unwrap() as u32);
        let mut frame=driver.observe();
        let mut previous=None;
        let mut entry_hp=0;
        let mut boss_hp=None;
        let mut cleared=false;
        let mut entries=Vec::new();
        let mut actions=Vec::new();
        let mut settlements=Vec::new();
        let mut drinks=[0u32;2];
        let mut discarded=[0u32;2];
        let mut elites=0;
        let mut loss=0;
        let mut gross_loss=0;
        let mut fingerprint=0u64;
        for (step,action) in job["native_tape"].as_array().unwrap().iter().enumerate() {
            let native=action.as_u64().unwrap() as usize;
            let view=frame.view();
            let combat=view.combat.is_some();
            let fight=if combat {Some((view.run.floor,driver.environment().encounter()))} else {None};
            if combat && previous!=fight {
                let (enc,room,boss)=fight.unwrap().1.unwrap();
                entry_hp=hp(view);
                entries.push(json!([step,view.run.floor,enc,room,boss,entry_hp]));
                if boss==1 {boss_hp=Some(entry_hp);}
            }
            let local=(0..view.menu.len()).find(|&i|frame.native_index(i)==Some(native)).expect("audit physical action must bind");
            match view.menu[native] {
                DrinkPotion{..}|UsePotionOutOfCombat{..}=>drinks[usize::from(!combat)]+=1,
                DiscardPotion{..}=>discarded[usize::from(!combat)]+=1,
                _=>{}
            }
            if combat {actions.push(json!([step,native]));}
            let next=driver.step(&frame,local).expect("audit native action must execute");
            fingerprint=fingerprint.rotate_left(7)^native as u64;
            let after=next.view();
            let next_fight=if after.combat.is_some(){Some((after.run.floor,driver.environment().encounter()))}else{None};
            let death=driver.environment().outcome()==Some(Outcome::Death);
            if combat && (next_fight!=fight || driver.environment().outcome().is_some()) {
                let (_,room,boss)=fight.unwrap().1.unwrap();
                let settled_hp=if death {0} else {hp(after)};
                settlements.push(json!([step,settled_hp]));
                loss+=entry_hp-settled_hp;gross_loss+=(entry_hp-settled_hp).max(0);
                if !death && room=="Elite"{elites+=1;}
                if !death && boss==1 {cleared=true;}
            }
            previous=fight;frame=next;
        }
        let status=if cleared {"Boss1Clear"} else if driver.environment().outcome()==Some(Outcome::Death) {"Death"} else {"Open"};
        result.push(json!({"world":job["seed"],"actions":actions,"settlements":settlements,"entries":entries,"status":status,
            "boss_hp":boss_hp,"elites":elites,"loss":loss,"gross_loss":gross_loss,"drinks":drinks,"discarded":discarded,"hash":fingerprint}));
    }
    fs::write(work.join("episodes.json"),serde_json::to_vec(&result).unwrap()).unwrap();
}
