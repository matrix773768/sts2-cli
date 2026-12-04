#[derive(Clone)]
enum SavedStep {
    Next(std::rc::Rc<Driver>), End(Value), Reveal(&'static str), Error(&'static str)
}
fn deterministic_step(mut branch:Driver,local:usize,st:&mut NightStats)->SavedStep {
    let frame=branch.observe();
    sts2_core::combat_loop::REP9B_PRE_DRAW.with(|v|v.set(Some(planning_boundary)));
    sts2_core::REP12_OPEN.with(|v|v.set(true));sts2_core::REP12_SPECULATIVE.with(|v|v.set(true));
    let moved=std::panic::catch_unwind(std::panic::AssertUnwindSafe(||branch.step(&frame,local)));
    sts2_core::REP12_SPECULATIVE.with(|v|v.set(false));sts2_core::REP12_OPEN.with(|v|v.set(false));
    sts2_core::combat_loop::REP9B_PRE_DRAW.with(|v|v.set(None));
    st.known+=sts2_core::REP12_KNOWN.with(|v|v.replace(0));st.steps+=1;
    match moved {
        Err(err)=>{
            if let Some(h)=err.downcast_ref::<sts2_core::OpenSettled>(){return SavedStep::End(json!({"terminal":true,"hp":h.0}))}
            match err.downcast_ref::<&str>(){
                Some(&"rep12-c")=>{let s=PLAN_C.with(|v|v.borrow_mut().take().unwrap());SavedStep::End(json!(spire_engine::public::boundary_board(&s)))}
                Some(&"rep12-draw")=>SavedStep::Reveal("rep12-draw"),Some(&"rep12-chance")=>SavedStep::Reveal("rep12-chance"),
                _=>SavedStep::Error("exception")
            }
        }
        Ok(Err(_))=>SavedStep::Error("native_error"),
        Ok(Ok(after))=>{
            if after.view().combat.is_none()||branch.environment().outcome().is_some(){SavedStep::End(json!({"terminal":true,"hp":if branch.environment().outcome()==Some(Outcome::Death){0}else{hp(after.view())}}))}
            else{SavedStep::Next(std::rc::Rc::new(branch))}
        }
    }
}
fn night_plan_cached(root:&Driver,a:&Assets,f:&Features,r:&Rules,net:&Policy,prior:&[usize],salt:u64,contract:&Value)->NightMenu{
    use std::{collections::{HashMap,BTreeSet},rc::Rc};
    let mut out=NightMenu{choices:vec![],trace:vec![],prefixes:vec![],reference:false,reveal:None,stats:NightStats::default(),first:Default::default()};
    let shell=Rc::new(Driver::from_environment(root.environment().search_copy(salt)));
    let hand=shell.environment().night_hand();let enemies=shell.environment().night_enemies();
    let limit=contract["limit"].as_u64().unwrap().clamp(4,256) as usize;let plans=contract["plans"].as_array().unwrap();let confident=ints(&contract["confident"]);
    let mut seen=BTreeSet::new();let mut memory:HashMap<Vec<usize>,SavedStep>=HashMap::new();let mut priors=HashMap::new();
    for trial in 0..=plans.len(){
        if out.stats.steps>=limit || out.stats.logical>=limit*7{out.stats.exhausted+=plans.len()+1-trial;break}
        let reference=trial==0;let mut guide=if reference{None}else{Some(Guided::new(&plans[trial-1]))};
        let mut branch=shell.clone();let mut actions=vec![];let mut end=None;let reason;out.stats.paths+=1;
        let start=out.stats.steps;let before_release=out.stats.locks_released;
        loop{
            if out.stats.steps>=limit || out.stats.logical>=limit*7 || (reference && actions.len()>=(limit/2).max(2)){reason="budget";out.stats.exhausted+=1;break}
            // A cache key is the exact physical sequence since this single sanitized root.
            let mut observer=(*branch).clone();let frame=observer.observe();let v=frame.view();
            let greedy=||*priors.entry(actions.clone()).or_insert_with(||if actions.is_empty(){prior[0]}else{open_scores(v,a,f,r,net)[0]});
            let next=match guide.as_mut(){Some(g)=>g.choose(&branch,v,&hand,&enemies,greedy,&mut out.stats),None=>Some({let mut greedy=greedy;greedy()})};
            let Some(next)=next else{reason="unavailable";out.stats.illegal+=1;break};
            let Some(local)=(0..v.menu.len()).find(|&i|frame.native_index(i)==Some(next)) else{reason="binding";out.stats.illegal+=1;break};
            if actions.is_empty(){out.first.insert(next);}
            actions.push(next);out.stats.logical+=1;
            let moved=if let Some(m)=memory.get(&actions){out.stats.cache_hits+=1;m.clone()}else{
                let m=deterministic_step(observer,local,&mut out.stats);memory.insert(actions.clone(),m.clone());m
            };
            match moved{
                SavedStep::Next(next)=>branch=next,
                SavedStep::End(value)=>{reason=if value["terminal"]==true{"terminal"}else{"boundary"};end=Some(value);break}
                SavedStep::Error(why)=>{out.stats.illegal+=1;reason=why;break}
                SavedStep::Reveal(why)=>{
                    reason=why;out.stats.chance+=1;out.stats.draw+=usize::from(why=="rep12-draw");
                    out.prefixes.push(json!({"prefix":&actions[..actions.len()-1],"reveal_action":next,"reference":reference}));
                    if trial==1 && actions.len()==1{if let PlayCard{hand_idx,..}=v.menu[next]{if confident.contains(&hand_idx){out.reveal=Some(next)}}}break
                }
            }
        }
        if let Some(value)=end{
            if reference{out.reference=true}
            if seen.insert(actions.clone()){if out.choices.iter().any(|o|o["end"]==value){out.stats.uncertain+=1}
                out.choices.push(json!({"actions":actions,"end":value,"rank":trial,"reference":reference}));}
            else{out.stats.repeated+=1;}
        }
        out.trace.push(json!({"trial":trial,"steps":out.stats.steps-start,"exit":reason,"unlock_edges":out.stats.locks_released-before_release}));
    }
    out
}
