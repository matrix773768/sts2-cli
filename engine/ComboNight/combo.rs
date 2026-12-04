#[derive(Default)]
struct NightStats {
    steps:usize, chance:usize, draw:usize, known:usize, paths:usize, repeated:usize, uncertain:usize,
    illegal:usize, exhausted:usize, locks_released:usize, target_rebound:usize, blocked:usize, rolled:usize,
}
struct NightMenu {choices:Vec<Value>,trace:Vec<Value>,prefixes:Vec<Value>,reference:bool,reveal:Option<usize>,stats:NightStats,first:std::collections::BTreeSet<usize>}
fn ints(v:&Value)->Vec<usize>{v.as_array().unwrap().iter().map(|x|x.as_u64().unwrap() as usize).collect()}
struct Guided {
    slots:Vec<usize>,left:Vec<usize>,priority:Vec<usize>,targets:Vec<Vec<i64>>,edges:Vec<(usize,usize,f64)>,aux:i64,roll:bool,
}
impl Guided{
    fn new(p:&Value)->Self{
        let slots=ints(&p["sub"]);
        Self{left:slots.clone(),slots,priority:ints(&p["priority"]),targets:p["targets"].as_array().unwrap().iter().map(|v|v.as_array().unwrap().iter().map(|x|x.as_i64().unwrap()).collect()).collect(),
        edges:p["edges"].as_array().unwrap().iter().map(|v|(v[0].as_u64().unwrap() as usize,v[1].as_u64().unwrap() as usize,v[2].as_f64().unwrap())).collect(),
        aux:p["aux"].as_i64().unwrap(),roll:p["roll"]==true}
    }
    fn choose(&mut self,branch:&Driver,v:View,hand:&[u32],enemies:&[u32],prior:impl FnOnce()->usize,st:&mut NightStats)->Option<usize>{
        if self.aux>=0{let i=self.aux as usize;self.aux=-1;return Some(i)}
        if v.combat.unwrap().choice.is_some(){return Some(prior())}
        let current=branch.environment().night_hand();let foes=branch.environment().night_enemies();
        let mut ready=vec![];let mut end=None;
        for (i,m) in v.menu.iter().enumerate().filter(|(i,_)|Some(*i)!=v.masked){
            match m{
                PlayCard{hand_idx,target}=>{
                    if let Some(slot)=hand.iter().position(|u|*u==current[*hand_idx]){
                        if self.left.contains(&slot){ready.push((slot,i,target.and_then(|x|foes.get(x as usize)).copied()));}
                    }
                }
                EndTurn=>end=Some(i),_=>{}
            }
        }
        if !ready.is_empty(){
            // Scheduler intersects the learned partial order with the current legal menu after every action.
            let mut eligible=self.priority.iter().copied().find(|s|ready.iter().any(|a|a.0==*s)&&!self.edges.iter().any(|(a,z,_)|z==s&&self.left.contains(a)));
            while eligible.is_none(){
                let edge=self.edges.iter().enumerate().filter(|(_,(a,z,_))|self.left.contains(a)&&ready.iter().any(|v|v.0==*z)).min_by(|a,b|a.1.2.total_cmp(&b.1.2)).map(|x|x.0);
                if let Some(i)=edge{self.edges.remove(i);st.locks_released+=1;}else{break}
                eligible=self.priority.iter().copied().find(|s|ready.iter().any(|a|a.0==*s)&&!self.edges.iter().any(|(a,z,_)|z==s&&self.left.contains(a)));
            }
            let slot=eligible.unwrap_or(ready[0].0);let pos=self.slots.iter().position(|s|*s==slot).unwrap();
            let targets=&self.targets[pos];let mut chosen=None;
            for (rank,&target) in targets.iter().enumerate(){
                let uid=if target<0{None}else{enemies.get(target as usize).copied()};
                if let Some(r)=ready.iter().find(|r|r.0==slot&&r.2==uid){chosen=Some(r.1);st.target_rebound+=usize::from(rank>0);break}
            }
            let i=chosen.unwrap_or_else(||{st.target_rebound+=1;ready.iter().find(|r|r.0==slot).unwrap().1});
            self.left.retain(|s|*s!=slot);return Some(i)
        }
        if self.roll || end.is_none(){
            let i=prior();
            if let PlayCard{hand_idx,..}=v.menu[i] {
                if !hand.contains(&current[hand_idx]){st.rolled+=1;return Some(i)}
            }
            if end.is_none(){return Some(i)}
        }
        st.blocked+=self.left.len();end
    }
}
fn night_plan(root:&Driver,a:&Assets,f:&Features,r:&Rules,net:&Policy,prior:&[usize],salt:u64,contract:&Value)->NightMenu{
    let mut out=NightMenu{choices:vec![],trace:vec![],prefixes:vec![],reference:false,reveal:None,stats:NightStats::default(),first:Default::default()};
    let shell=Driver::from_environment(root.environment().search_copy(salt));let hand=shell.environment().night_hand();let enemies=shell.environment().night_enemies();
    let limit=contract["limit"].as_u64().unwrap().clamp(4,256) as usize;let plans=contract["plans"].as_array().unwrap();let confident=ints(&contract["confident"]);
    let mut seen=std::collections::BTreeSet::new();
    for trial in 0..=plans.len(){
        if out.stats.steps>=limit{out.stats.exhausted+=plans.len()+1-trial;break}
        let reference=trial==0;let mut guide=if reference{None}else{Some(Guided::new(&plans[trial-1]))};
        let mut branch=shell.clone();let mut actions=vec![];let mut finish=None;let mut reason="boundary";out.stats.paths+=1;
        let start=out.stats.steps;let before_release=out.stats.locks_released;
        loop{
            if out.stats.steps>=limit || (reference && actions.len()>=(limit/2).max(2)){reason="budget";out.stats.exhausted+=1;break}
            let frame=branch.observe();let v=frame.view();
            let greedy=||if actions.is_empty(){prior[0]}else{open_scores(v,a,f,r,net)[0]};
            let next=match guide.as_mut(){Some(g)=>g.choose(&branch,v,&hand,&enemies,greedy,&mut out.stats),None=>Some(greedy())};
            let Some(next)=next else{reason="unavailable";out.stats.illegal+=1;break};
            let Some(local)=(0..v.menu.len()).find(|&i|frame.native_index(i)==Some(next)) else{reason="binding";out.stats.illegal+=1;break};
            if actions.is_empty(){out.first.insert(next);}
            actions.push(next);out.stats.steps+=1;
            sts2_core::combat_loop::REP9B_PRE_DRAW.with(|v|v.set(Some(planning_boundary)));
            sts2_core::REP12_OPEN.with(|v|v.set(true));sts2_core::REP12_SPECULATIVE.with(|v|v.set(true));
            let moved=std::panic::catch_unwind(std::panic::AssertUnwindSafe(||branch.step(&frame,local)));
            sts2_core::REP12_SPECULATIVE.with(|v|v.set(false));sts2_core::REP12_OPEN.with(|v|v.set(false));
            sts2_core::combat_loop::REP9B_PRE_DRAW.with(|v|v.set(None));out.stats.known+=sts2_core::REP12_KNOWN.with(|v|v.replace(0));
            match moved{
                Err(err)=>{
                    if let Some(h)=err.downcast_ref::<sts2_core::OpenSettled>(){finish=Some(json!({"terminal":true,"hp":h.0}));reason="terminal";}
                    else{match err.downcast_ref::<&str>(){
                        Some(&"rep12-c")=>{let s=PLAN_C.with(|v|v.borrow_mut().take().unwrap());finish=Some(json!(spire_engine::public::boundary_board(&s)));},
                        Some(&why @ ("rep12-chance"|"rep12-draw"))=>{
                            reason=why;out.stats.chance+=1;out.stats.draw+=usize::from(why=="rep12-draw");
                            out.prefixes.push(json!({"prefix":&actions[..actions.len()-1],"reveal_action":next,"reference":reference}));
                            if trial==1 && actions.len()==1{if let PlayCard{hand_idx,..}=v.menu[next]{if confident.contains(&hand_idx){out.reveal=Some(next)}}}
                        }
                        _=>{reason="exception";out.stats.illegal+=1;}
                    }}
                    break
                }
                Ok(Err(_))=>{reason="native_error";out.stats.illegal+=1;break}
                Ok(Ok(after))=>{
                    if after.view().combat.is_none()||branch.environment().outcome().is_some(){finish=Some(json!({"terminal":true,"hp":if branch.environment().outcome()==Some(Outcome::Death){0}else{hp(after.view())}}));reason="terminal";break}
                }
            }
        }
        if let Some(end)=finish{
            if reference{out.reference=true;}
            if seen.insert(actions.clone()){
                if out.choices.iter().any(|o|o["end"]==end){out.stats.uncertain+=1}
                out.choices.push(json!({"actions":actions,"end":end,"rank":trial,"reference":reference}));
            }else{out.stats.repeated+=1;}
        }
        out.trace.push(json!({"trial":trial,"steps":out.stats.steps-start,"exit":reason,"unlock_edges":out.stats.locks_released-before_release}));
    }
    out
}
